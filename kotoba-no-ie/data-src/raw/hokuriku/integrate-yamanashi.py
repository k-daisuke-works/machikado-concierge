#!/usr/bin/env python3
"""山梨県27市町村の統合スクリプト（2026-11-29）。batch-u〜w の収集結果を追記。二重実行ガード付き。"""
import csv
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent.parent  # data-src
CHK = "2026-11-29"
PREF, PNAME = "19", "山梨県"

def load(name):
    with open(SRC / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))

cities = load("cities.csv"); centers = load("centers.csv"); rules = load("rules.csv")
have_cities = {r[0] for r in cities[1:]}
have_centers = {r[0] for r in centers[1:]}
new_cities, new_centers, new_rules = [], [], []

def city(code, name, url, note):
    if code in have_cities: print("skip city", code); return
    new_cities.append([code, PREF, PNAME, name, CHK, url, note, "no"])

def center(cid, code, name, tel, addr, url):
    if cid in have_centers: print("skip center", cid); return
    new_centers.append([cid, code, name, tel, addr, url, CHK])

def rule(code, typ, value, cid, pri=5):
    new_rules.append([code, str(pri), typ, value, cid])

def districts(code, cid, lst):
    for d in lst: rule(code, "district", d, cid)

def towns(code, cid, lst):
    for t in lst: rule(code, "town", t, cid, pri=10)

def default_city(code, name, cname, tel, addr, url, note="全域1センター"):
    city(code, name, url, note)
    cid = f"{code}-01"
    center(cid, code, cname, tel, addr, url)
    rule(code, "default", "", cid, pri=1)

# ===== 全域1センター (23) =====
default_city("19346", "市川三郷町", "市川三郷町地域包括支援センター", "055-272-1106", "西八代郡市川三郷町市川大門1790-3（市川三郷町役場 本庁舎内）", "https://www.town.ichikawamisato.yamanashi.jp/20life/10welfare/chiikihoukatsushien.html")
default_city("19364", "早川町", "早川町地域包括支援センター", "0556-45-2363", "南巨摩郡早川町高住758番地（早川町役場本庁舎1階 福祉保健課内）", "https://www.town.hayakawa.yamanashi.jp/town/organization/welfare.html")
default_city("19365", "身延町", "身延町地域包括支援センター", "0556-20-4611", "南巨摩郡身延町切石117-1（中富すこやかセンター）", "https://www.town.minobu.lg.jp/page/2066.html")
default_city("19366", "南部町", "南部町地域包括支援センター", "0556-64-4836", "南巨摩郡南部町内船4473-1（南部町役場南部分庁舎 福祉保健課内）", "https://www.town.nanbu.yamanashi.jp/kakuka/fukushihoken/TiikiHokatuSienCenter.html")
default_city("19368", "富士川町", "富士川町地域包括支援センター", "0556-22-4615", "南巨摩郡富士川町天神中條1134（富士川町役場 福祉保健課 包括支援センター）", "https://www.town.fujikawa.yamanashi.jp/soshiki/hukushihoken/houkatsushien/")
default_city("19384", "昭和町", "昭和町地域包括支援センター", "055-275-4815", "中巨摩郡昭和町押越616（昭和町役場 福祉介護課内）", "https://www.town.showa.yamanashi.jp/soshiki/12/1548.html")
default_city("19422", "道志村", "道志村地域包括支援センター", "0554-52-2113", "南都留郡道志村6181-1（道志村役場 住民健康課内）", "http://www.vill.doshi.lg.jp/ka/info.php?if_id=95")
default_city("19423", "西桂町", "西桂町地域包括支援センター", "0555-25-4000", "南都留郡西桂町小沼1500-1（西桂町役場 福祉保健課）", "https://www.town.nishikatsura.yamanashi.jp/div/0002/pdf/houkatsu/R6zaigenrisuto20240909.pdf")
default_city("19424", "忍野村", "忍野村地域包括支援センター", "0555-20-5211", "南都留郡忍野村忍草1445-1（忍野村保健福祉センター内）", "https://www.vill.oshino.lg.jp/page/1477.html")
default_city("19425", "山中湖村", "山中湖村地域包括支援センター", "0555-62-9976", "南都留郡山中湖村山中237-1（山中湖村役場 福祉健康課 地域包括支援係）", "https://www.vill.yamanakako.lg.jp/info/60")
default_city("19429", "鳴沢村", "鳴沢村地域包括支援センター", "0555-85-3081", "南都留郡鳴沢村1584番地（鳴沢村保健センター）", "https://www.vill.narusawa.yamanashi.jp/gyosei/soshikikarasagasu/fukushihokenka/nenkin_hoken/1/658.html")
default_city("19430", "富士河口湖町", "富士河口湖町地域包括支援センター", "0555-72-6037", "南都留郡富士河口湖町船津1700番地（富士河口湖町役場 健康増進課内）", "https://www.town.fujikawaguchiko.lg.jp/info/info.php?if_id=1887")
default_city("19442", "小菅村", "小菅村地域包括支援センター", "0428-87-9321", "北都留郡小菅村4631-1（つながるキッチン・小菅村社会福祉協議会 地域包括ケア部）", "https://www.kosugeshakyou.com/houkatsu")
default_city("19443", "丹波山村", "丹波山村地域包括支援センター", "0428-88-0211", "北都留郡丹波山村890番地", "https://www.kaigokensaku.mhlw.go.jp/19/index.php?CityCd=194433&FacilityId=4687&ServiceCd=101&action_kouhyou_pref_seikatu_detail_101_detail=true")
default_city("19203", "都留市", "都留市地域包括支援センター", "0554-46-5114", "都留市下谷2516-1（いきいきプラザ都留）", "https://www.city.tsuru.yamanashi.jp/soshiki/choujukaigo/koreifukushi_hokatsu_t/11092.html")
default_city("19204", "山梨市", "山梨市地域包括支援センター", "0553-23-0294", "山梨市小原西843（市役所東館2階 高齢者・介護支援課内）", "https://www.city.yamanashi.yamanashi.jp/site/shinsei-navi/1011.html")
default_city("19205", "大月市", "大月市地域包括支援センター", "0554-23-8034", "大月市大月2-6-20（大月市役所内）", "https://www.city.otsuki.yamanashi.jp/health/korei/houkatu.html")
default_city("19206", "韮崎市", "韮崎市地域包括支援センター", "0551-23-4313", "韮崎市本町三丁目6番3号（韮崎市保健福祉センター内）", "https://www.city.nirasaki.lg.jp/soshikiichiran/chojukaigoka/kaigoshientanto/2/1315.html")
default_city("19208", "北杜市", "北杜市地域包括支援センター", "0551-42-1336", "北杜市高根町村山北割3261番地（北杜市役所高根総合支所内）", "https://www.city.hokuto.yamanashi.jp/docs/1087.html")
default_city("19209", "甲斐市", "甲斐市地域包括支援センター", "055-278-1689", "甲斐市篠原2610番地（甲斐市役所 新館15番窓口（長寿推進課内））", "https://www.city.kai.yamanashi.jp/page/4332.html")
default_city("19211", "上野原市", "上野原市地域包括支援センター", "0554-62-3128", "上野原市上野原3163", "https://www.city.uenohara.yamanashi.jp/page/2451.html")
default_city("19212", "甲州市", "甲州市地域包括支援センター", "0553-32-5600", "甲州市塩山上於曽1085-1（甲州市役所本庁1階 介護支援課内）", "https://www.city.koshu.yamanashi.jp/docs/2021102000024/")
default_city("19213", "中央市", "中央市地域包括支援センター", "055-274-8558", "中央市臼井阿原301番地1", "https://www.city.chuo.yamanashi.jp/soshiki/tyoujyu/center/374.html")

# ===== 甲府市（地区型・9か所） =====
KF = "https://www.city.kofu.lg.jp/k046/p002815.html"
city("19201", "甲府市", KF, "地区型")
kofu = [
    ("甲府市東地域包括支援センター", "055-233-6421", "甲府市城東4-13-15（城東病院1階）", ["琢美", "東", "富士川"]),
    ("甲府市南東地域包括支援センター", "055-223-0103", "甲府市国玉町951-1（トリアス1階）", ["里垣", "玉諸", "甲運"]),
    ("甲府市西地域包括支援センター", "055-220-7677", "甲府市上石田1-8-20（やさしい手甲府敷地内）", ["貢川", "石田", "池田", "新田"]),
    ("甲府市南西地域包括支援センター", "055-220-2315", "甲府市大里町5315（おおくにいきいきプラザ2階）", ["国母", "大国", "大里"]),
    ("甲府市南地域包括支援センター", "055-242-2055", "甲府市住吉5-24-14", ["伊勢", "住吉", "湯田", "山城"]),
    ("甲府市北東地域包括支援センター", "055-252-3398", "甲府市塚原町359", ["相川", "北新", "新紺屋"]),
    ("甲府市北西地域包括支援センター", "055-252-4165", "甲府市羽黒町1657-5", ["千塚", "羽黒", "千代田", "能泉", "宮本"]),
    ("甲府市中央地域包括支援センター", "055-225-2345", "甲府市宝1-10-5（甲府共立診療所1階）", ["春日", "相生", "穴切", "朝日"]),
    ("甲府市笛南地域包括支援センター", "055-266-4220", "甲府市下向山町910（健康の杜センターアネシス内）", ["中道", "上九一色"]),
]
for i, (name, tel, addr, areas) in enumerate(kofu, 1):
    cid = f"19201-{i:02d}"
    center(cid, "19201", name, tel, addr, KF)
    districts("19201", cid, areas)

# ===== 南アルプス市（地区型） =====
MA = "https://www.city.minami-alps.yamanashi.jp/docs/1209.html"
city("19207", "南アルプス市", MA, "地区型")
center("19207-01", "19207", "南アルプス市地域包括支援センター", "055-282-7339", "南アルプス市小笠原376（市役所介護福祉課内）", MA)
center("19207-02", "19207", "南アルプス市北部地域包括支援センター", "055-288-1440", "南アルプス市在家塚1156-1（白根げんき館）", MA)
districts("19207", "19207-01", ["若草", "櫛形", "甲西"])
districts("19207", "19207-02", ["八田", "白根", "芦安"])

# ===== 笛吹市（旧町型） =====
FB = "https://www.city.fuefuki.yamanashi.jp/chojyukaigo/kenko/fukushiippan/chiikihokatsu.html"
city("19210", "笛吹市", FB, "地区型（旧町単位）")
center("19210-01", "19210", "笛吹市北部長寿包括支援センター", "055-261-1907", "笛吹市石和町市部800（笛吹市役所保健福祉館内）", FB)
center("19210-02", "19210", "笛吹市東部長寿包括支援センター", "0553-34-8221", "笛吹市一宮町末木807-6（笛吹市役所一宮支所内）", FB)
center("19210-03", "19210", "笛吹市南部長寿包括支援センター", "055-225-3368", "笛吹市八代町南917（笛吹市役所八代支所内）", FB)
districts("19210", "19210-01", ["石和町", "春日居町"])
districts("19210", "19210-02", ["御坂町", "一宮町"])
districts("19210", "19210-03", ["八代町", "境川町", "芦川町"])

# ===== 富士吉田市（本センター全域＋ブランチは町名） =====
FY = "https://www.city.fujiyoshida.yamanashi.jp/page/1393.html"
FYB = "https://www.city.fujiyoshida.yamanashi.jp/page/2209.html"
city("19202", "富士吉田市", FY, "本センター全域＋ブランチ（町名型）")
center("19202-01", "19202", "富士吉田市地域包括支援センター", "0555-22-1111", "富士吉田市下吉田6-1-1（市役所東庁舎1階 健康長寿課内）", FY)
center("19202-02", "19202", "地域包括支援センターブランチなごやか", "0555-24-7088", "富士吉田市大明見5-21-31（元気ステーションあるっさ内）", FYB)
center("19202-03", "19202", "地域包括支援センターブランチすこやか", "0555-21-1213", "富士吉田市下吉田4-2-15（富楽時内）", FYB)
center("19202-04", "19202", "地域包括支援センターブランチほがらか", "0555-24-5334", "富士吉田市松山1613（特別養護老人ホーム芙蓉荘内）", FYB)
center("19202-05", "19202", "地域包括支援センターブランチさわやか", "0555-22-4111", "富士吉田市上吉田東7-11-1（富士吉田市立病院内）", FYB)
center("19202-06", "19202", "地域包括支援センターブランチはれやか", "080-1022-1766", "富士吉田市上吉田東4-8-4（慶和荘シンビオシス内）", FYB)
rule("19202", "default", "", "19202-01", pri=1)
towns("19202", "19202-02", ["白糸町", "寿町", "寿団地", "富士見町", "小明見", "向原", "東町"])
towns("19202", "19202-03", ["幸町", "中村", "仲町", "西町", "曙町", "お茶屋町", "宮下町", "弁天町", "しんや", "大明見", "中央区", "西吉田団地"])
towns("19202", "19202-04", ["赤坂", "ときわ台", "西丸尾", "緑ヶ丘", "浅間町", "竜ヶ丘", "旭町", "新町", "松山", "中曽根"])
towns("19202", "19202-05", ["上宿", "中宿"])
towns("19202", "19202-06", ["下宿", "新屋", "鐘山"])

def append(name, rows):
    if not rows: return
    with open(SRC / name, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        for r in rows: w.writerow(r)

append("cities.csv", new_cities)
append("centers.csv", new_centers)
append("rules.csv", new_rules)
print(f"cities +{len(new_cities)}, centers +{len(new_centers)}, rules +{len(new_rules)}")
