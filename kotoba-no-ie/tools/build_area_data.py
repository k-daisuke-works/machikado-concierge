#!/usr/bin/env python3
"""地域包括支援センター管轄データの生成スクリプト。

data-src/ のCSV群（ルール方式）から、アプリが読む展開済みJSON
（data/index.json と data/pref-<都道府県コード>.json）を生成する。

入力:
  cities.csv    city_code,pref_code,pref_name,city_name,checked,source_url,unit_note,strict
  centers.csv   center_id,city_code,name,tel,addr,source_url,source_checked
  rules.csv     city_code,priority,match_type(town/elem/school_ward/default/district),match_value,center_id
                （default は match_value 空。市内全域が1センターの自治体用で、
                 町名ルール等の例外に当たらない町はすべてこのセンターになる）
                （district は match_value が地区名（旧市町村名など）。地区を選ぶと
                 センターが決まる自治体用で、町名データがなくても収録できる）
  town_elem.csv city_code,town,elem        （町名→小学校。1町に複数行ありうる）
  elem_ward.csv city_code,elem,ward        （小学校→中学校区）
  town_ward.csv city_code,town,ward        （任意。町名→行政区。区のある市のみ。
                                            アプリの区絞り込み専用で、管轄の解決には使わない）

展開ロジック（町ごとに担当センターの候補を計算する）:
  1. town ルールがあればそれが最優先（部分例外）。
  2. なければ町名の各小学校について、elem ルール→無ければその中学校区の school_ward ルール。
  3. 候補が1つなら town_center、複数なら split_towns（ラベルは中学校区、同じなら小学校名）。

必須検証（未カバー町名・重複・電話番号形式・参照整合性）の1つでも失敗したら
生成を中断し、終了コード1で終わる（strict=yes の市区町村の未カバーは失敗、
それ以外は警告）。

使い方: python3 tools/build_area_data.py [--date YYYY-MM-DD]
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data-src"
OUT = ROOT / "data"
TEL_RE = re.compile(r"^0\d{1,4}-\d{1,4}-\d{4}$")


def read_csv(name):
    with open(SRC / name, encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.DictReader(f) if any((v or "").strip() for v in row.values())]


def norm_town(s):
    """生成時の機械的な表記ゆれ吸収（ヶ/ケ・ヵ/カ、全角数字→半角）。"""
    s = (s or "").strip()
    s = s.replace("ヶ", "ケ").replace("ヵ", "カ")
    s = s.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    return s


def main():
    date = "2026-11-29"
    if "--date" in sys.argv:
        date = sys.argv[sys.argv.index("--date") + 1]

    cities = {r["city_code"]: r for r in read_csv("cities.csv")}
    centers = read_csv("centers.csv")
    rules = read_csv("rules.csv")
    town_elem = read_csv("town_elem.csv")
    elem_ward = read_csv("elem_ward.csv")
    town_ward = read_csv("town_ward.csv") if (SRC / "town_ward.csv").exists() else []

    errors = []
    warnings = []

    # --- 検証: 重複 ---
    seen = set()
    for r in rules:
        key = (r["city_code"], r["priority"], r["match_type"], r["match_value"])
        if key in seen:
            errors.append(f"ルール重複: {key}")
        seen.add(key)
    seen = set()
    for c in centers:
        if c["center_id"] in seen:
            errors.append(f"センターID重複: {c['center_id']}")
        seen.add(c["center_id"])
    seen = set()
    for t in town_elem:
        key = (t["city_code"], norm_town(t["town"]), t["elem"])
        if key in seen:
            errors.append(f"町名→小学校の重複: {key}")
        seen.add(key)
    seen = set()
    for e in elem_ward:
        key = (e["city_code"], e["elem"], e["ward"])
        if key in seen:
            errors.append(f"小学校→中学校区の重複: {key}")
        seen.add(key)

    # --- 検証: 電話番号形式 ---
    for c in centers:
        if not TEL_RE.match((c["tel"] or "").strip()):
            errors.append(f"電話番号の形式が不正: {c['center_id']} {c['tel']}")

    # --- 検証: 参照整合性 ---
    center_ids = {c["center_id"] for c in centers}
    for r in rules:
        if r["center_id"] not in center_ids:
            errors.append(f"ルールが存在しないセンターを参照: {r}")
        if r["city_code"] not in cities:
            errors.append(f"ルールが存在しない市区町村を参照: {r}")
    for c in centers:
        if c["city_code"] not in cities:
            errors.append(f"センターが存在しない市区町村を参照: {c['center_id']}")
    ward_of = {}
    for e in elem_ward:
        ward_of.setdefault((e["city_code"], e["elem"]), []).append(e["ward"])
    for t in town_elem:
        if (t["city_code"], t["elem"]) not in ward_of:
            errors.append(f"小学校の中学校区が未登録: {t['city_code']} {t['elem']}（町名 {t['town']}）")
    known_towns = {(t["city_code"], norm_town(t["town"])) for t in town_elem}
    for tw in town_ward:
        if tw["city_code"] not in cities:
            errors.append(f"区データが存在しない市区町村を参照: {tw}")
        elif (tw["city_code"], norm_town(tw["town"])) not in known_towns:
            errors.append(f"区データが未収録の町名を参照: {tw['city_code']} {tw['town']}")

    if errors:
        print("生成を中断しました。検証エラー:")
        for e in errors:
            print(" -", e)
        return 1

    # --- 展開 ---
    def expand(code):
        meta = cities[code]
        cobj = {"code": code, "name": meta["city_name"], "checked": meta["checked"],
                "centers": {}, "town_center": {}, "split_towns": {}}
        for c in centers:
            if c["city_code"] == code:
                cobj["centers"][c["center_id"]] = {
                    "name": c["name"], "tel": c["tel"], "addr": c["addr"],
                    "src": c["source_url"], "src_checked": c["source_checked"]}
        twmap = {}
        ward_order = []
        for r in town_ward:
            if r["city_code"] == code:
                twmap.setdefault(norm_town(r["town"]), []).append(r["ward"])
                if r["ward"] not in ward_order:
                    ward_order.append(r["ward"])
        if twmap:
            cobj["wards"] = ward_order
            cobj["town_ward"] = {t: sorted(ws, key=ward_order.index) for t, ws in twmap.items()}
        crules = [r for r in rules if r["city_code"] == code]
        defaults = [r["center_id"] for r in crules if r["match_type"] == "default"]
        if len(defaults) > 1:
            errors.append(f"defaultルールが複数: {code}")
        elif defaults:
            cobj["default_center"] = defaults[0]
        district_rules = [r for r in crules if r["match_type"] == "district"]
        if district_rules:
            seen_label = {}
            districts = []
            for r in sorted(district_rules, key=lambda r: (int(r["priority"] or 99), r["match_value"])):
                label = r["match_value"]
                if label in seen_label:
                    if seen_label[label] != r["center_id"]:
                        errors.append(f"地区ラベルの重複（異なるセンター）: {code} {label}")
                    continue
                seen_label[label] = r["center_id"]
                districts.append({"label": label, "c": r["center_id"]})
            cobj["districts"] = districts
        town_rules = {norm_town(r["match_value"]): r["center_id"] for r in crules if r["match_type"] == "town"}
        elem_rules = {r["match_value"]: r["center_id"] for r in crules if r["match_type"] == "elem"}
        ward_rules = {r["match_value"]: r["center_id"] for r in crules if r["match_type"] == "school_ward"}
        split_rules = {}
        for r in crules:
            if r["match_type"] == "town_split" and "|" in (r["match_value"] or ""):
                tname, label = r["match_value"].split("|", 1)
                split_rules.setdefault(norm_town(tname), []).append({"label": label, "c": r["center_id"]})
        if split_rules:
            cobj["split_label"] = "区域"
        towns = {}
        for t in town_elem:
            if t["city_code"] == code:
                towns.setdefault(norm_town(t["town"]), []).append(t["elem"])
        uncovered = []
        for town, elems in sorted(towns.items()):
            if town in town_rules:
                cobj["town_center"][town] = town_rules[town]
                continue
            cand = {}  # center_id -> (ward, elem)
            for elem in elems:
                for ward in ward_of[(code, elem)]:
                    cid = elem_rules.get(elem) or ward_rules.get(ward)
                    if cid:
                        cand[cid] = (ward, elem)
            if not cand:
                uncovered.append(town)
            elif len(cand) == 1:
                cobj["town_center"][town] = next(iter(cand))
            else:
                wards = {w for w, _ in cand.values()}
                pairs = []
                used = set()
                for cid, (ward, elem) in cand.items():
                    label = ward if len(wards) > 1 else elem
                    if label in used:
                        label = elem
                    used.add(label)
                    pairs.append({"label": label, "c": cid})
                cobj["split_towns"][town] = sorted(pairs, key=lambda x: x["label"])
        # 町名ルールのみで決まる町（町名→小学校の対応表がない自治体）
        for town, cid in town_rules.items():
            if town not in cobj["town_center"] and town not in cobj["split_towns"]:
                cobj["town_center"][town] = cid
        # 町内分割ルール（行政区などで1つの町が複数センターに分かれる）
        for town, pairs in split_rules.items():
            seen_lbl = {}
            for p in pairs:
                if p["label"] in seen_lbl and seen_lbl[p["label"]] != p["c"]:
                    errors.append(f"町内分割ラベルの重複（異なるセンター）: {code} {town} {p['label']}")
                seen_lbl[p["label"]] = p["c"]
            cobj["town_center"].pop(town, None)
            cobj["split_towns"][town] = sorted(pairs, key=lambda x: x["label"])
        return cobj, uncovered

    built = {}
    for code, meta in cities.items():
        cobj, uncovered = expand(code)
        built[code] = cobj
        if cobj.get("default_center"):
            uncovered = []
        if uncovered:
            msg = f"{meta['city_name']}: 未カバー町名 {len(uncovered)}件: {uncovered[:20]}"
            if (meta.get("strict") or "").lower() == "yes":
                errors.append(msg)
            else:
                warnings.append(msg)

    for w in warnings:
        print("警告:", w)
    if errors:
        print("生成を中断しました。検証エラー:")
        for e in errors:
            print(" -", e)
        return 1

    # --- 出力 ---
    OUT.mkdir(exist_ok=True)
    prefs = {}
    for code, meta in cities.items():
        prefs.setdefault(meta["pref_code"], {})[code] = built[code]
    import hashlib
    def content_version(payload):
        h = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]
        return f"{date}-{h}"
    for pref_code, cmap in prefs.items():
        data = {"version": content_version(cmap), "pref_code": pref_code, "cities": cmap}
        with open(OUT / f"pref-{pref_code}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    index_cities = [
        {"code": code, "name": m["city_name"], "pref": m["pref_name"], "pref_code": m["pref_code"]}
        for code, m in sorted(cities.items())]
    index = {"version": content_version(index_cities), "cities": index_cities}
    with open(OUT / "index.json", "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, separators=(",", ":"))
    print(f"生成完了: 都道府県 {len(prefs)} 件 / 市区町村 {len(cities)} 件 (base date {date}, versionは内容ハッシュ付き)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
