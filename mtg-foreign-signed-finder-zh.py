#!/usr/bin/env python3
"""
mtg-foreign-signed-finder-zh.py：查一张万智牌在 TCGplayer 和 Card Kingdom 上，哪些版本有外语（非英文）在卖。
这是中文版，功能和 mtg-foreign-signed-finder.py 完全一样，只是提示和输出是中文。

用法:
  python3 mtg-foreign-signed-finder-zh.py "Lightning Bolt"
  python3 mtg-foreign-signed-finder-zh.py "Sol Ring" --site tcg
  python3 mtg-foreign-signed-finder-zh.py "Simic Signet" -l 法语 --foil
  python3 mtg-foreign-signed-finder-zh.py "Sol Ring" -l fr,de,jp
  python3 mtg-foreign-signed-finder-zh.py "Lightning Bolt" -l 英语,日语 --signed
  python3 mtg-foreign-signed-finder-zh.py "Liliana, Dreadhorde General" --site ck
  python3 mtg-foreign-signed-finder-zh.py "Lightning Bolt" --debug     # 打印接口原始字段，排查用

依赖: pip install requests
"""
import argparse
import html
import json
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from unicodedata import east_asian_width

import requests

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")

# 语言代码 -> (TCGplayer 的语言名, 中文名, 可以接受的别名)。代码取 TCGplayer 的 languageAbbreviation
LANGS = {
    "EN": ("English",     "英语",     ["eng", "english", "英", "英语", "英文"]),
    "JP": ("Japanese",    "日语",     ["ja", "jpn", "japanese", "日", "日语", "日文"]),
    "CS": ("Chinese (S)", "简体中文", ["zhs", "chs", "sc", "simplified", "简", "简体", "简中", "简体中文"]),
    "CT": ("Chinese (T)", "繁体中文", ["zht", "cht", "tc", "traditional", "繁", "繁体", "繁中", "繁体中文"]),
    "KR": ("Korean",      "韩语",     ["ko", "kor", "korean", "韩", "韩语", "韩文"]),
    "DE": ("German",      "德语",     ["ger", "deu", "german", "德", "德语", "德文"]),
    "FR": ("French",      "法语",     ["fra", "fre", "french", "法", "法语", "法文"]),
    "IT": ("Italian",     "意大利语", ["ita", "italian", "意", "意语", "意大利语", "意大利文"]),
    "SP": ("Spanish",     "西班牙语", ["es", "spa", "spanish", "西", "西语", "西班牙语", "西班牙文"]),
    "PT": ("Portuguese",  "葡萄牙语", ["por", "portuguese", "葡", "葡语", "葡萄牙语", "葡萄牙文"]),
    "RU": ("Russian",     "俄语",     ["rus", "russian", "俄", "俄语", "俄文"]),
    "PH": ("Phyrexian",   "非瑞克西亚语", ["phy", "phyrexian", "非瑞克西亚", "非瑞克西亚语"]),
}
# 一个别名展开成多个代码
LANG_GROUPS = {"zh": ["CS", "CT"], "cn": ["CS", "CT"], "chinese": ["CS", "CT"],
               "中": ["CS", "CT"], "中文": ["CS", "CT"]}
TCG_NAME_TO_CODE = {name: code for code, (name, _, _) in LANGS.items()}
FINISH_ZH = {"Foil": "闪", "Normal": "平"}
# 默认：除英语以外的所有语言
FOREIGN = [c for c in LANGS if c != "EN"]

# TCGplayer 上的签名卡都是卖家拍照的 custom 挂单，签名信息写在卖家填的标题/描述里。
# 先去掉只是看起来像签名的词（如 Signature Spellbook 系列、Signature Foil 版本、not signed）
SIGNED_RE = re.compile(r"\bsigned\b|\bautograph(ed)?\b|\bsignature\b|\bartist proof\b", re.I)
NOT_SIGNED_RE = re.compile(
    r"\b(not|never|no)\s+(been\s+)?signed\b|\bno\s+signature\b|"
    r"\bsignature\s+(spellbook|foil|series|edition)\b|"
    # shipping wording, e.g. "shipped with signature confirmation"
    r"\bsignature\s+(confirmation|confirm|required|on\s+delivery|tracking|service)\b|"
    r"\b(require|requires|required|with)\s+(a\s+)?signature\s+(upon|on|at)\s+delivery\b", re.I)


def clean_html(t: str) -> str:
    t = html.unescape(html.unescape(t or ""))  # TCGplayer escapes the HTML twice
    return " ".join(re.sub(r"<[^>]+>", " ", t).replace("\xa0", " ").split())


def listing_text(x) -> str:
    cd = x.get("customData") or {}
    return f"{clean_html(cd.get('title'))} {clean_html(cd.get('description'))}"


def listing_title(x) -> str:
    """卖家写的标题，描述有新内容时也带上"""
    cd = x.get("customData") or {}
    title, desc = clean_html(cd.get("title")), clean_html(cd.get("description"))
    if not desc or desc in title:
        return title[:100]
    probe = NOT_SIGNED_RE.sub(lambda m: " " * len(m.group()), desc)
    m = None if SIGNED_RE.search(title) else SIGNED_RE.search(probe)
    if m:  # show the part of the description that mentions the signature
        start = max(0, m.start() - 40)
        snippet = ("..." if start else "") + desc[start:m.end() + 50].strip()
        if m.end() + 50 < len(desc):
            snippet += "..."
        return f"{title[:50]} | {snippet}"
    return f"{title} | {desc}"[:100]


def is_signed(x) -> bool:
    if x.get("listingType") != "custom":
        return False
    return bool(SIGNED_RE.search(NOT_SIGNED_RE.sub(" ", listing_text(x))))


def signed_ok(signed: bool, mode: str) -> bool:
    return mode == "all" or (mode == "signed") == signed

# Card Kingdom 版本描述里出现这些词，视为外语版本
LANG_RE = re.compile(
    r"\b(japanese|jpn|jp|chinese|korean|german|french|italian|spanish|"
    r"portuguese|russian|phyrexian)\b", re.I)
CK_WORD_TO_CODE = {"japanese": "JP", "jpn": "JP", "jp": "JP", "korean": "KR",
                   "german": "DE", "french": "FR", "italian": "IT", "spanish": "SP",
                   "portuguese": "PT", "russian": "RU", "phyrexian": "PH"}


def parse_langs(value: str):
    """'jp,cs' / 'ja zh' / '法语,德语' -> ['JP', 'CS']"""
    codes = []
    for tok in re.split(r"[,，、\s]+", value.strip()):
        t = tok.lower()
        if not t:
            continue
        if t in LANG_GROUPS:
            found = LANG_GROUPS[t]
        else:
            found = [c for c, (name, zh, aliases) in LANGS.items()
                     if t == c.lower() or t == name.lower() or t in aliases]
        if not found:
            raise argparse.ArgumentTypeError(
                f"不认识的语言 '{tok}'，可用代码: {', '.join(LANGS)}（或 zh = 简繁中文）")
        codes += [c for c in found if c not in codes]
    return codes


def finish_ok(is_foil: bool, finish: str) -> bool:
    return finish == "all" or (finish == "foil") == is_foil


def describe_search(site: str, name: str, args) -> str:
    """例如 '正在 TCGplayer 上找法语闪的 Simic Signet...'"""
    if set(args.langs) == set(FOREIGN):
        lang = "外语"
    elif set(args.langs) == set(LANGS):
        lang = "任意语言"
    else:
        names = [LANGS[c][1] for c in args.langs]
        lang = names[0] if len(names) == 1 else "、".join(names[:-1]) + "或" + names[-1]
    signed = {"signed": "签名", "unsigned": "无签名"}.get(args.signed, "")
    finish = {"foil": "闪", "nonfoil": "平"}.get(args.finish, "")
    what = lang + signed + finish
    return f"正在 {site} 上找{what}的 {name}..." if what else f"正在 {site} 上找 {name}..."


def pad(s: str, width: int) -> str:
    """按终端显示宽度补空格（中文字符算两格）"""
    w = sum(2 if east_asian_width(ch) in "WF" else 1 for ch in s)
    return s + " " * max(0, width - w)


def progress(msg: str):
    """在 stderr 上原地刷新的一行进度（只在终端里显示）"""
    if sys.stderr.isatty():
        sys.stderr.write("\r\033[K" + msg)
        sys.stderr.flush()


# ---------------- 通用 ----------------
def base_name(s: str) -> str:
    """去掉括号里的版本说明，例如 'Lightning Bolt (Borderless)' -> 'lightning bolt'"""
    return re.sub(r"\s*[\(\[].*?[\)\]]", "", s).strip().lower()


def name_matches(query: str, product_name: str, fuzzy: bool = False) -> bool:
    q = query.strip().lower()
    b = base_name(product_name)
    if b == q:
        return True
    if q in [f.strip() for f in b.split("//")]:  # 分体牌（双面牌两家网站都只用正面名字）
        return True
    return fuzzy and q in product_name.lower()


def post_json(s, url, body, params=None, tries=3):
    r = None
    for i in range(tries):
        r = s.post(url, params=params, json=body, timeout=30)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(3 * (i + 1))
            continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()
    return r.json()


# ---------------- TCGplayer ----------------
TCG_SEARCH = "https://mp-search-api.tcgplayer.com/v1/search/request"
TCG_LISTINGS = "https://mp-search-api.tcgplayer.com/v1/product/{pid}/listings"
LISTING_FILTERS = {"term": {"sellerStatus": "Live", "channelId": 0},
                   "range": {"quantity": {"gte": 1}},
                   "exclude": {"channelExclusion": 0}}


def tcg_session():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "application/json",
                      "Origin": "https://www.tcgplayer.com",
                      "Referer": "https://www.tcgplayer.com/"})
    return s


def tcg_search(s, name, delay, max_products, fuzzy, debug):
    products, frm, size = [], 0, 50
    for _ in range(6):  # 最多翻 6 页搜索结果
        body = {"algorithm": "sales_synonym_v2", "from": frm, "size": size,
                "filters": {"term": {"productLineName": ["magic"],
                                     "productTypeName": ["Cards"]},
                            "range": {}, "match": {}},
                "listingSearch": {"context": {"cart": {}}, "filters": LISTING_FILTERS},
                "context": {"cart": {}, "shippingCountry": "US"},
                "settings": {"useFuzzySearch": False, "didYouMean": {}},
                "sort": {}}
        block = post_json(s, TCG_SEARCH, body, params={"q": name, "isList": "false"})["results"][0]
        items = block.get("results", [])
        if debug and frm == 0:
            print(f"[debug] TCG 搜索 totalResults={block.get('totalResults')}")
            if items:
                print("[debug] 第一条结果的字段:", sorted(items[0].keys()))
        hits = 0
        for it in items:
            pname = it.get("productName", "")
            if name_matches(name, pname, fuzzy):
                hits += 1
                products.append({"id": int(it["productId"]), "name": pname,
                                 "set": it.get("setName", "")})
        frm += size
        # 结果按相关度排序：已经找到过、这一页又一个都没匹配上，就停
        if not items or frm >= block.get("totalResults", 0) or (products and hits == 0):
            break
        if len(products) >= max_products:
            break
        time.sleep(delay)
    return products[:max_products]


def tcg_listings(s, pid, langs, delay, max_pages=10, listing_types=None):
    out, frm, size = [], 0, 50
    for _ in range(max_pages):
        filters = json.loads(json.dumps(LISTING_FILTERS))
        if langs:
            filters["term"]["language"] = langs
        if listing_types:
            filters["term"]["listingType"] = listing_types
        body = {"filters": filters, "from": frm, "size": size,
                "sort": {"field": "price+shipping", "order": "asc"},
                "context": {"shippingCountry": "US", "cart": {}},
                "aggregations": ["listingType"]}
        block = post_json(s, TCG_LISTINGS.format(pid=pid), body)["results"][0]
        items = block.get("results", [])
        out.extend(items)
        frm += size
        if not items or frm >= block.get("totalResults", 0):
            break
        time.sleep(delay)
    return out


def run_tcg(name, args):
    print(f"\n{describe_search('TCGplayer', name, args)}")
    s = tcg_session()
    products = tcg_search(s, name, args.delay, args.max_products, args.fuzzy, args.debug)
    print(f"=== TCGplayer：找到 {len(products)} 个匹配的版本，逐个查挂单 ===")
    site_rep = report_site(args, "tcg")
    if site_rep is not None:
        site_rep["total"] = len(products)
    if not products:
        print("没找到。检查牌名拼写（用英文名），或加 --fuzzy。")
        return 0

    if args.debug:  # 不加语言过滤看一页，核对语言字段的真实取值
        sample = tcg_listings(s, products[0]["id"], None, args.delay, max_pages=1)
        print(f"[debug] {products[0]['name']} 的挂单语言分布:",
              Counter(x.get("language") for x in sample))
        if sample:
            print("[debug] 挂单字段:", sorted(sample[0].keys()))

    tcg_langs = [LANGS[c][0] for c in args.langs]
    # 签名卡一定是拍照挂单，直接让接口只返回这类
    types = ["custom"] if args.signed == "signed" else None
    found, warned = 0, False
    for i, p in enumerate(products, 1):
        progress(f"  [{i}/{len(products)}] {p['set']}")
        time.sleep(args.delay)
        try:
            items = tcg_listings(s, p["id"], tcg_langs, args.delay, listing_types=types)
        except requests.HTTPError as e:
            progress("")
            print(f"  ! {p['set']} / {p['name']}：请求失败 {e}")
            continue
        if any(x.get("language") not in tcg_langs for x in items) and not warned:
            progress("")
            print("  ! 注意：语言过滤似乎没生效，已在本地排除其他语言的挂单")
            warned = True
        groups = defaultdict(lambda: {"n": 0, "qty": 0, "min": None})
        signed_rows = []
        for x in items:
            lang = x.get("language", "?")
            if lang not in tcg_langs:
                continue
            printing = x.get("printing", "?")
            if not finish_ok(printing.lower() == "foil", args.finish):
                continue
            if not signed_ok(is_signed(x), args.signed):
                continue
            if args.signed == "signed":  # 签名卡每张都不一样，逐条列出
                signed_rows.append(x)
                continue
            g = groups[(lang, printing)]
            g["n"] += 1
            g["qty"] += int(x.get("quantity") or 0)
            price = float(x.get("price") or 0)
            g["min"] = price if g["min"] is None else min(g["min"], price)
        if not groups and not signed_rows:
            continue
        found += 1
        if site_rep is not None:
            url = f"https://www.tcgplayer.com/product/{p['id']}"
            for (lang, printing), g in sorted(groups.items()):
                site_rep["rows"].append({"set": p["set"], "url": url,
                                         "code": TCG_NAME_TO_CODE.get(lang, lang),
                                         "foil": str(printing).lower() == "foil",
                                         "n": g["n"], "qty": g["qty"], "price": g["min"]})
            for x in signed_rows:
                site_rep["rows"].append({"set": p["set"], "url": url, "signed": True,
                                         "code": TCG_NAME_TO_CODE.get(x.get("language"), "?"),
                                         "foil": str(x.get("printing", "")).lower() == "foil",
                                         "price": float(x.get("price") or 0),
                                         "condition": x.get("condition", ""),
                                         "seller": x.get("sellerName", ""),
                                         "title": listing_title(x)})
        progress("")
        print(f"\n[{p['set']}] {p['name']}")
        print(f"  https://www.tcgplayer.com/product/{p['id']}")
        for (lang, printing), g in sorted(groups.items()):
            code = TCG_NAME_TO_CODE.get(lang, "??")
            zh = LANGS[code][1] if code in LANGS else lang
            print(f"    {code} {pad(zh, 12)} {FINISH_ZH.get(printing, printing)}"
                  f"  {g['n']:>3} 条挂单 / 共 {g['qty']:>3} 张   最低 ${g['min']:.2f}")
        for x in signed_rows:
            code = TCG_NAME_TO_CODE.get(x.get("language"), "??")
            zh = LANGS[code][1] if code in LANGS else x.get("language", "?")
            print(f"    {code} {pad(zh, 12)} {FINISH_ZH.get(x.get('printing'), x.get('printing', '?'))}"
                  f"  ${float(x.get('price') or 0):>8.2f}  {x.get('condition', '')}"
                  f"  [{x.get('sellerName', '')}]\n        \"{listing_title(x)}\"")
    progress("")
    print(f"\nTCGplayer 小结：{len(products)} 个版本里，{found} 个有符合条件的挂单。")
    return found


# ---------------- Card Kingdom ----------------
CK_URL = "https://api.cardkingdom.com/api/v2/pricelist"
CK_CACHE = Path.home() / ".cache" / "mtg-foreign-signed-finder" / "ck_pricelist.json"


def ck_load(max_age_h):
    if CK_CACHE.exists() and time.time() - CK_CACHE.stat().st_mtime < max_age_h * 3600:
        text = CK_CACHE.read_text()
    else:
        print("下载 Card Kingdom 全量价格表（文件较大，会缓存）...")
        r = requests.get(CK_URL, headers={"User-Agent": UA}, timeout=180)
        r.raise_for_status()
        text = r.text
        CK_CACHE.parent.mkdir(parents=True, exist_ok=True)
        CK_CACHE.write_text(text)
    data = json.loads(text)
    return data.get("data", []) if isinstance(data, dict) else data


def run_ck(name, args):
    print(f"\n{describe_search('Card Kingdom', name, args)}")
    if args.signed == "signed":
        print("Card Kingdom 不卖签名卡，跳过。")
        if report_site(args, "ck") is not None:
            report_site(args, "ck")["note"] = "Card Kingdom 不卖签名卡，跳过。"
        return 0
    items = ck_load(args.cache_hours)
    matches = [it for it in items if name_matches(name, it.get("name", ""), args.fuzzy)]
    print(f"=== Card Kingdom：价格表里有 {len(matches)} 条匹配 ===")
    if args.debug:
        if items:
            print("[debug] 价格表字段:", sorted(items[0].keys()))
        for it in matches:
            print("[debug]", it.get("sku"), "|", it.get("edition"), "|",
                  it.get("name"), "|", it.get("variation"), "| foil:", it.get("is_foil"))

    foreign = []
    for it in matches:
        # 只看版本描述和系列名，不看牌名，否则 "Phyrexian Arena" 这类牌会被误判
        text = " ".join(str(it.get(k) or "") for k in ("variation", "edition"))
        m = LANG_RE.search(text)
        word = m.group(1).lower() if m else None
        if word is None:
            code = "EN"
        elif word == "chinese":
            code = "CT" if "traditional" in text.lower() else "CS"
        else:
            code = CK_WORD_TO_CODE[word]
        is_foil = str(it.get("is_foil")).lower() == "true"
        if code in args.langs and finish_ok(is_foil, args.finish):
            foreign.append((code, is_foil, it))
    site_rep = report_site(args, "ck")
    if site_rep is not None:
        site_rep["total"] = len(foreign)
        for code, is_foil, it in foreign:
            var = f" ({it['variation']})" if it.get("variation") else ""
            site_rep["rows"].append({
                "set": f"{it.get('edition')}{var}", "code": code, "foil": is_foil,
                "url": f"https://www.cardkingdom.com/{str(it.get('url', '')).lstrip('/')}",
                "price": float(it.get("price_retail") or 0), "stock": int(it.get("qty_retail") or 0)})
    if not foreign:
        print("没有符合条件的版本（语言按版本描述判断）。")
        return 0
    for code, is_foil, it in foreign:
        var = f" ({it['variation']})" if it.get("variation") else ""
        print(f"\n[{it.get('edition')}] {it.get('name')}{var}")
        print(f"  https://www.cardkingdom.com/{str(it.get('url', '')).lstrip('/')}")
        print(f"    {code} {pad(LANGS[code][1], 12)} {'闪' if is_foil else '平'}"
              f"  售价 ${it.get('price_retail')}   库存 {it.get('qty_retail')}")
    print(f"\nCard Kingdom 小结：{len(foreign)} 条符合条件的版本。")
    return len(foreign)


# ---------------- Cardmarket ----------------
# Cardmarket's website is behind Cloudflare and its API needs a seller account,
# so listings can't be read. Its public catalog and price guide downloads are open:
# they give every printing and its prices (all languages together), and the script
# builds product links with Cardmarket's own filters already applied.
CM_PRODUCTS_URL = "https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_1.json"
CM_PRICES_URL = "https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_1.json"
CM_PRODUCT_PAGE = "https://www.cardmarket.com/en/Magic/Products"
SCRYFALL_SEARCH = "https://api.scryfall.com/cards/search"
# Cardmarket idLanguage numbers. It has no Phyrexian
CM_LANG_ID = {"EN": 1, "FR": 2, "DE": 3, "SP": 4, "IT": 5, "CS": 6,
              "JP": 7, "PT": 8, "RU": 9, "KR": 10, "CT": 11}


def cached_json(url, filename, max_age_h, msg):
    path = CK_CACHE.parent / filename
    if path.exists() and time.time() - path.stat().st_mtime < max_age_h * 3600:
        text = path.read_text()
    else:
        print(msg)
        r = requests.get(url, headers={"User-Agent": UA}, timeout=180)
        r.raise_for_status()
        text = r.text
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return json.loads(text)


def scryfall_sets(name):
    """Cardmarket idProduct -> (set name, release date), from Scryfall."""
    out = {}
    s = requests.Session()
    s.headers.update({"User-Agent": "mtg-foreign-signed-finder/1.0", "Accept": "application/json"})
    url = SCRYFALL_SEARCH
    params = {"q": f'!"{name}"', "unique": "prints",
              "include_extras": "true", "include_variations": "true"}
    while url:
        r = s.get(url, params=params, timeout=30)
        if r.status_code == 404:  # no such card
            break
        r.raise_for_status()
        d = r.json()
        for c in d.get("data", []):
            if c.get("cardmarket_id"):
                out[c["cardmarket_id"]] = (c.get("set_name", ""), c.get("released_at", ""))
        url, params = (d.get("next_page"), None) if d.get("has_more") else (None, None)
        time.sleep(0.1)  # Scryfall asks for 50-100 ms between requests
    return out


def cm_link(pid, code, args):
    q = {"idProduct": pid}
    if code:
        q["language"] = CM_LANG_ID[code]
    if args.finish != "all":
        q["isFoil"] = "Y" if args.finish == "foil" else "N"
    if args.signed != "all":
        q["isSigned"] = "Y" if args.signed == "signed" else "N"
    return f"{CM_PRODUCT_PAGE}?{urlencode(q)}"


def euro(v):
    return f"€{v:.2f}" if v else "-"


def run_cm(name, args):
    print(f"\n{describe_search('Cardmarket', name, args)}")
    usable = [c for c in args.langs if c in CM_LANG_ID]
    if not usable:
        print("Cardmarket 没有这些语言的筛选，跳过。")
        return 0
    products = cached_json(CM_PRODUCTS_URL, "cm_products.json", args.cache_hours,
                           "下载 Cardmarket 商品目录（文件较大，会缓存）...")["products"]
    matches = [p for p in products if name_matches(name, p.get("name", ""), args.fuzzy)
               and not p.get("name", "").startswith("Art Series:")]  # art cards, not playable
    if not matches:
        print("没找到。检查牌名拼写（用英文名），或加 --fuzzy。")
        return 0
    guide = cached_json(CM_PRICES_URL, "cm_price_guide.json", args.cache_hours,
                        "下载 Cardmarket 价格指导（文件较大，会缓存）...")
    prices = {g["idProduct"]: g for g in guide.get("priceGuides", [])}
    try:
        sets = scryfall_sets(name)
    except requests.RequestException as e:
        print(f"  ! 没能从 Scryfall 拿到系列名（{e}），用系列编号代替")
        sets = {}
    matches.sort(key=lambda p: sets.get(p["idProduct"], ("", ""))[1], reverse=True)
    matches = matches[:args.max_products]

    # 默认的语言范围在页面上就是"不按语言筛选"
    default_langs = set(args.langs) in (set(FOREIGN), set(LANGS))
    link_langs = [None] if default_langs else usable
    print(f"=== Cardmarket：找到 {len(matches)} 个匹配的版本 ===")
    print("Cardmarket 有反爬，脚本没法确认有没有货。")
    print("每个链接打开就是已经套好筛选条件的商品页。")
    if default_langs and set(args.langs) == set(FOREIGN):
        print("链接没有按语言筛选（页面里会包含英文挂单）；用 -l 指定语言可以得到按语言筛选的链接。")
    left_out = [LANGS[c][1] for c in args.langs if c not in CM_LANG_ID and not default_langs]
    if left_out:
        print(f"Cardmarket 没有{'、'.join(left_out)}的筛选，已略过。")

    site_rep = report_site(args, "cm")
    if site_rep is not None:
        site_rep["total"] = len(matches)
    for p in matches:
        pid = p["idProduct"]
        set_name = sets.get(pid, (f"Cardmarket 系列 #{p.get('idExpansion')}", ""))[0]
        g = prices.get(pid, {})
        print(f"\n[{set_name}] {p['name']}")
        parts = []
        if args.finish != "foil":
            parts.append(f"平 最低 {euro(g.get('low'))}，趋势 {euro(g.get('trend'))}")
        if args.finish != "nonfoil" and (g.get("low-foil") or g.get("trend-foil")):
            parts.append(f"闪 最低 {euro(g.get('low-foil'))}，趋势 {euro(g.get('trend-foil'))}")
        if parts:
            print(f"  价格指导（所有语言合计）：{' | '.join(parts)}")
        for code in link_langs:
            label = f"{code} {LANGS[code][1]}：" if code else ""
            print(f"    {label}{cm_link(pid, code, args)}")
        if site_rep is not None:
            site_rep["rows"].append({
                "set": f"{set_name}: {p['name']}" if p["name"].lower() != name.lower() else set_name,
                "guide": " · ".join(parts),
                "links": [(f"{c} {md_lang(c)}" if c else "", cm_link(pid, c, args)) for c in link_langs]})
    print(f"\nCardmarket 小结：列出 {len(matches)} 个版本（打开链接查看有没有货）。")
    return len(matches)


MSG_CSV_NO_NAME = "CSV 里找不到牌名那一列。现有的列：{cols}"
L = {
    "lang": lambda c: LANGS[c][1] if c in LANGS else c,
    "foil": "闪", "normal": "平", "colon": "：", "sep": "、",
    "not_found": "没找到这张卡", "site_error": "**{site}**：出错（{e}）",
    "tcg_some": "{total} 个版本里有 {n} 个有符合条件的挂单",
    "tcg_none": "{total} 个版本里没有符合条件的挂单",
    "tcg_head": "| 版本 | 语言 | 闪/平 | 挂单 / 张数 | 最低价 |",
    "tcg_head_signed": "| 版本 | 语言 | 闪/平 | 价格 | 品相 | 卖家 | 卖家写的标题 |",
    "listings": "{n} 条 / {qty} 张",
    "ck_none": "没有符合条件的版本", "ck_some": "{n} 个符合条件的版本",
    "ck_head": "| 版本 | 语言 | 闪/平 | 售价 | 库存 |",
    "cm_some": "{n} 个版本，只给链接（打开查看有没有货）",
    "cm_head": "| 版本 | 价格指导（所有语言合计） | 筛选好的链接 |", "open": "打开",
    "cheapest": "最便宜：{set} {lang}{finish}，${price:.2f}（{site}）",
    "non_english": "外语", "any_lang": "任意语言",
    "finish_all": "闪平都看", "finish_foil": "只看闪", "finish_nonfoil": "只看平",
    "signed_all": "签名不限", "signed_signed": "只看签名", "signed_unsigned": "排除签名",
    "conditions": "语言：{lang} · {finish} · {signed} · 网站：{sites}",
    "title": "{name} 外语/签名版本查询", "overview": "总览",
    "card": "卡", "qty": "数量", "cheapest_col": "最便宜", "error_cell": "出错",
    "qty_suffix": "（{qty} 张）", "saved": "已导出 Markdown：{path}",
}


# ---------------- Markdown report ----------------
def md_cell(v) -> str:
    return " ".join(str(v).split()).replace("|", "\\|")


def md_lang(code: str) -> str:
    return L["lang"](code)


class Report:
    """Collects results while searching, then writes them as Markdown tables."""

    def __init__(self):
        self.cards = []

    def start(self, name, qty=1):
        self.cards.append({"name": name, "qty": qty, "sites": {}})

    def site(self, key):
        if not self.cards:
            self.start("?")
        return self.cards[-1]["sites"].setdefault(
            key, {"total": None, "rows": [], "note": "", "error": ""})


def report_site(args, key):
    rep = getattr(args, "report", None)
    return rep.site(key) if rep is not None else None


def cheapest(card):
    """Lowest priced row on TCGplayer / Card Kingdom (in stock), or None."""
    best = None
    for key in ("tcg", "ck"):
        for r in card["sites"].get(key, {}).get("rows", []):
            if key == "ck" and not r.get("stock"):
                continue
            if r.get("price") and (best is None or r["price"] < best[1]["price"]):
                best = (key, r)
    return best


def cheapest_text(card):
    best = cheapest(card)
    if not best:
        return ""
    key, r = best
    return L["cheapest"].format(set=r["set"], lang=md_lang(r["code"]),
                                finish=L["foil"] if r["foil"] else L["normal"],
                                price=r["price"], site=SITE_TITLES[key])


SITE_TITLES = {"tcg": "TCGplayer", "ck": "Card Kingdom", "cm": "Cardmarket"}


def site_markdown(key, s):
    out = []
    if s["error"]:
        return [L["site_error"].format(site=SITE_TITLES[key], e=md_cell(s["error"])), ""]
    if s["note"]:
        return [f"**{SITE_TITLES[key]}**{L['colon']}{s['note']}", ""]
    rows, total = s["rows"], s["total"] or 0
    if key == "tcg":
        printings = len({r["url"] for r in rows})
        if not total:
            return [f"**TCGplayer**{L['colon']}{L['not_found']}", ""]
        out.append(f"**TCGplayer**{L['colon']}" + (L["tcg_some"].format(total=total, n=printings)
                                                     if rows else L["tcg_none"].format(total=total)))
        if not rows:
            return out + [""]
        signed = any(r.get("signed") for r in rows)
        out.append("")
        out.append(L["tcg_head_signed"] if signed else L["tcg_head"])
        out.append("| --- " * (7 if signed else 5) + "|")
        last = None
        for r in rows:
            first = f"[{md_cell(r['set'])}]({r['url']})" if r["url"] != last else ""
            last = r["url"]
            fin = L["foil"] if r["foil"] else L["normal"]
            if signed:
                out.append(f"| {first} | {md_lang(r['code'])} | {fin} | ${r['price']:.2f} | "
                           f"{md_cell(r['condition'])} | {md_cell(r['seller'])} | {md_cell(r['title'])} |")
            else:
                out.append(f"| {first} | {md_lang(r['code'])} | {fin} | "
                           f"{L['listings'].format(n=r['n'], qty=r['qty'])} | ${r['price']:.2f} |")
    elif key == "ck":
        if not rows:
            return [f"**Card Kingdom**{L['colon']}{L['ck_none']}", ""]
        out.append(f"**Card Kingdom**{L['colon']}" + L["ck_some"].format(n=len(rows)))
        out.append("")
        out.append(L["ck_head"])
        out.append("| --- " * 5 + "|")
        for r in rows:
            out.append(f"| [{md_cell(r['set'])}]({r['url']}) | {md_lang(r['code'])} | "
                       f"{L['foil'] if r['foil'] else L['normal']} | ${r['price']:.2f} | {r['stock']} |")
    elif key == "cm":
        if not rows:
            return [f"**Cardmarket**{L['colon']}{L['not_found']}", ""]
        out.append(f"**Cardmarket**{L['colon']}" + L["cm_some"].format(n=len(rows)))
        out.append("")
        out.append(L["cm_head"])
        out.append("| --- " * 3 + "|")
        for r in rows:
            links = " · ".join(f"[{md_cell(label) or L['open']}]({url})" for label, url in r["links"])
            out.append(f"| {md_cell(r['set'])} | {md_cell(r['guide']) or '-'} | {links} |")
    return out + [""]


def conditions_text(args):
    if set(args.langs) == set(FOREIGN):
        lang = L["non_english"]
    elif set(args.langs) == set(LANGS):
        lang = L["any_lang"]
    else:
        lang = L["sep"].join(md_lang(c) for c in args.langs)
    sites = [k for k in ("tcg", "ck") if args.site in ("all", k)]
    if args.site == "cm" or args.cardmarket:
        sites.append("cm")
    return L["conditions"].format(
        lang=lang, finish=L["finish_" + args.finish], signed=L["signed_" + args.signed],
        sites=L["sep"].join(SITE_TITLES[k] for k in sites))


def write_markdown(args):
    rep = getattr(args, "report", None)
    if rep is None or not args.markdown:
        return
    cards = rep.cards
    title = cards[0]["name"] if len(cards) == 1 else Path(args.file).name if args.file else "MTG"
    lines = [f"# {L['title'].format(name=title)}", "",
             f"{datetime.now().strftime('%Y-%m-%d %H:%M')} · {conditions_text(args)}", ""]
    if len(cards) > 1:
        searched = [k for k in ("tcg", "ck", "cm") if any(k in c["sites"] for c in cards)]
        lines += [f"## {L['overview']}", "",
                  "| " + " | ".join([L["card"], L["qty"]] + [SITE_TITLES[k] for k in searched]
                                    + [L["cheapest_col"]]) + " |",
                  "| --- " * (3 + len(searched)) + "|"]
        for c in cards:
            cells = [md_cell(c["name"]), str(c["qty"])]
            for k in searched:
                s = c["sites"].get(k)
                if s is None:
                    cells.append("-")
                elif s["error"]:
                    cells.append(L["error_cell"])
                elif s["note"]:
                    cells.append("-")
                elif k == "tcg":
                    n = len({r["url"] for r in s["rows"]})
                    cells.append(f"{n} / {s['total'] or 0}" if n else "0")
                else:
                    cells.append(str(len(s["rows"])))
            best = cheapest(c)
            cells.append(f"${best[1]['price']:.2f}" if best else "-")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    for c in cards:
        if len(cards) > 1:
            lines += [f"## {md_cell(c['name'])}" + (L["qty_suffix"].format(qty=c["qty"]) if c["qty"] > 1 else ""), ""]
        for key in ("tcg", "ck", "cm"):
            if key in c["sites"]:
                lines += site_markdown(key, c["sites"][key])
        text = cheapest_text(c)
        if text:
            lines += [text, ""]
    path = Path(args.markdown).expanduser()
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(L["saved"].format(path=path))


# ---------------- decklists ----------------
BASIC_LANDS = {"plains", "island", "swamp", "mountain", "forest", "wastes",
               "snow-covered plains", "snow-covered island", "snow-covered swamp",
               "snow-covered mountain", "snow-covered forest"}
# Section headings used by Arena, MTGO, Moxfield and friends
SECTIONS = {"deck", "main", "maindeck", "mainboard", "main deck", "sideboard", "side",
            "commander", "commanders", "companion", "maybeboard", "maybe", "considering",
            "tokens", "about", "attractions", "stickers", "planes", "schemes"}
SKIP_SECTIONS = {"tokens", "about"}
CSV_NAME_COLS = ("name", "card name", "card", "cardname", "card_name")
CSV_QTY_COLS = ("count", "quantity", "qty", "amount", "copies", "number")


def clean_card_name(s: str) -> str:
    """'Lightning Bolt (M11) 149 *F*' -> 'Lightning Bolt'; 'Fire // Ice' -> 'Fire'"""
    s = re.sub(r"\^[^^]*\^", "", s)                              # Moxfield tags ^Tag^
    s = re.sub(r"\s+#\S+", "", s)                                # #tags
    s = re.sub(r"\s+\*[A-Za-z]+\*", "", s)                       # *F* *E* foil markers
    s = re.sub(r"\s*\[[^\]]*\]", "", s)                          # [SET]
    s = re.sub(r"\s+\([A-Za-z0-9_-]{2,8}\)(\s+\S+)?\s*$", "", s)  # (SET) 123
    s = re.split(r"\s+//?\s+", s)[0]                             # double-faced / split: front face (" // " or " / ")
    return " ".join(s.split())


def _parse_txt(text):
    cards, section = [], "deck"
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("//"):  # '// Sideboard' style headings and comments
            word = line.lstrip("/ ").lower().rstrip(":")
            if word in SECTIONS:
                section = word
            continue
        if line.lower().rstrip(":") in SECTIONS:
            section = line.lower().rstrip(":")
            continue
        if section in SKIP_SECTIONS:
            continue
        if line.upper().startswith("SB:"):  # MTGO sideboard prefix
            line = line[3:].strip()
        m = re.match(r"^(\d+)\s*[xX]?\s+(.+)$", line)
        qty, name = (int(m.group(1)), m.group(2)) if m else (1, line)
        cards.append((clean_card_name(name), qty))
    return cards


def _parse_csv(text, delimiter=None):
    import csv
    import io
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:4096], delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = ","
    rows = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    cols = {c.strip().lower(): c for c in (rows.fieldnames or [])}
    name_col = next((cols[c] for c in CSV_NAME_COLS if c in cols), None)
    qty_col = next((cols[c] for c in CSV_QTY_COLS if c in cols), None)
    if not name_col:
        raise ValueError(MSG_CSV_NO_NAME.format(cols=", ".join(rows.fieldnames or [])))
    cards = []
    for row in rows:
        name = (row.get(name_col) or "").strip()
        if not name:
            continue
        try:
            qty = int(float(row.get(qty_col) or 1)) if qty_col else 1
        except ValueError:
            qty = 1
        cards.append((clean_card_name(name), qty))
    return cards


def _parse_dek(text):
    """MTGO .dek: <Cards Quantity="4" Sideboard="false" Name="Lightning Bolt" ... />"""
    cards = []
    for tag in re.findall(r"<Cards\b[^>]*>", text):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        if attrs.get("Name"):
            cards.append((clean_card_name(html.unescape(attrs["Name"])), int(attrs.get("Quantity") or 1)))
    return cards


def parse_decklist(path):
    """Read a decklist file -> ([(name, total qty)], [skipped basic lands]). Order kept, duplicates merged."""
    p = Path(path).expanduser()
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    suffix = p.suffix.lower()
    if suffix == ".dek" or "<Cards " in text[:5000]:
        found = _parse_dek(text)
    elif suffix in (".csv", ".tsv"):
        found = _parse_csv(text, "\t" if suffix == ".tsv" else None)
    else:
        found = _parse_txt(text)
    merged, skipped = {}, []
    for name, qty in found:
        if not name:
            continue
        if name.lower() in BASIC_LANDS:
            if name not in skipped:
                skipped.append(name)
            continue
        key = name.lower()
        if key in merged:
            merged[key] = (merged[key][0], merged[key][1] + qty)
        else:
            merged[key] = (name, qty)
    return list(merged.values()), skipped


def search_card(name, args, qty=1):
    """Run every selected site for one card. Returns {site: count, "errors": [...]}."""
    if getattr(args, "report", None) is not None:
        args.report.start(name, qty)
    r = {"errors": []}
    if args.site in ("all", "tcg"):
        try:
            r["tcg"] = run_tcg(name, args)
        except Exception as e:
            progress("")
            print(f"TCGplayer 出错：{e}", file=sys.stderr)
            r["errors"].append("tcg")
            if report_site(args, "tcg") is not None:
                report_site(args, "tcg")["error"] = str(e)
    if args.site in ("all", "ck"):
        try:
            r["ck"] = run_ck(name, args)
        except Exception as e:
            print(f"Card Kingdom 出错：{e}", file=sys.stderr)
            r["errors"].append("ck")
            if report_site(args, "ck") is not None:
                report_site(args, "ck")["error"] = str(e)
    if args.site == "cm" or args.cardmarket:
        try:
            r["cm"] = run_cm(name, args)
        except Exception as e:
            print(f"Cardmarket 出错：{e}", file=sys.stderr)
            r["errors"].append("cm")
            if report_site(args, "cm") is not None:
                report_site(args, "cm")["error"] = str(e)
    return r


# ---------------- main ----------------
def main():
    lang_help = "  ".join(f"{c}={zh}" for c, (_, zh, _) in LANGS.items())
    ap = argparse.ArgumentParser(
        description="查万智牌在 TCGplayer / Card Kingdom 的外语版本",
        epilog=f"语言代码: {lang_help}  zh=简繁中文都要。"
               "也接受 ja/ko/es/de/fr 等常见缩写、英文全名和中文名（如 法语、日文），大小写不限。")
    ap.add_argument("name", nargs="?", help="牌的英文名，例如 \"Lightning Bolt\"（批量查卡表用 --file）")
    ap.add_argument("--file", "-f", metavar="卡表文件",
                    help="批量查一个卡表文件里的所有卡，代替单个牌名："
                         "Arena/MTGO/Moxfield 文本（.txt）、CSV/TSV 导出，或 MTGO 的 .dek")
    ap.add_argument("--site", default="all",
                    choices=["all", "tcg", "tcgplayer", "ck", "cardkingdom", "cm", "cardmarket"],
                    help="只查某一家，默认查 TCGplayer 和 Card Kingdom；cm/cardmarket = 只查 Cardmarket")
    ap.add_argument("--lang", "-l", dest="langs", type=parse_langs, default=None,
                    help="只看这些语言，多个用逗号分隔，例如 -l fr,de,jp 或 -l 法语,德语"
                         "（默认除英语外的所有语言，用 --signed 时默认所有语言；加 en 可以包含英语）")
    fin = ap.add_mutually_exclusive_group()
    fin.add_argument("--foil", dest="finish", action="store_const", const="foil",
                     help="只看闪卡")
    fin.add_argument("--nonfoil", dest="finish", action="store_const", const="nonfoil",
                     help="只看平卡")
    sig = ap.add_mutually_exclusive_group()
    sig.add_argument("--signed", dest="signed", action="store_const", const="signed",
                     help="只看签名卡，不加 -l 时不限语言（TCGplayer 按卖家写的挂单文字判断；Cardmarket 给出筛选链接；Card Kingdom 不支持）")
    sig.add_argument("--unsigned", dest="signed", action="store_const", const="unsigned",
                     help="排除签名卡")
    ap.set_defaults(finish="all", signed="all")
    ap.add_argument("--cardmarket", "--cm", action="store_true",
                    help="同时查 Cardmarket（默认不查；Cardmarket 有反爬，给出套好筛选的链接）")
    ap.add_argument("--markdown", "--md", metavar="文件",
                    help="同时把结果导出成 Markdown 报告（带链接的表格），例如 --md 结果.md")
    ap.add_argument("--fuzzy", action="store_true", help="放宽名称匹配（包含即可）")
    ap.add_argument("--delay", type=float, default=0.7, help="每次请求间隔秒数")
    ap.add_argument("--max-products", type=int, default=80, help="TCGplayer 最多查几个版本 / Cardmarket 最多列几个版本")
    ap.add_argument("--cache-hours", "--ck-cache-hours", dest="cache_hours", type=float, default=12,
                    help="Card Kingdom / Cardmarket 下载的数据缓存多少小时")
    ap.add_argument("--debug", action="store_true", help="打印接口原始字段")
    args = ap.parse_args()
    args.site = {"tcgplayer": "tcg", "cardkingdom": "ck", "cardmarket": "cm"}.get(args.site, args.site)
    if args.langs is None:  # --signed means any language; otherwise foreign only
        args.langs = list(LANGS) if args.signed == "signed" else list(FOREIGN)

    if args.file and args.name:
        ap.error("牌名和 --file 只能二选一")
    if not args.file and not args.name:
        ap.error("请输入牌名，或者用 --file 指定卡表")
    args.report = Report() if args.markdown else None
    if not args.file:
        search_card(args.name, args)
        write_markdown(args)
        return

    try:
        cards, skipped = parse_decklist(args.file)
    except (OSError, ValueError) as e:
        ap.error("读不了卡表：{e}".format(e=e))
    if not cards:
        ap.error("{path} 里没找到卡".format(path=args.file))
    print(f"卡表 {args.file}：要查 {len(cards)} 张卡。"
          + (" 跳过基本地：" + "、".join(skipped) + "。" if skipped else ""))
    print("TCGplayer 要逐个版本查，整副牌会比较久。")
    results = []
    for i, (name, qty) in enumerate(cards, 1):
        print(f"\n{'#' * 70}\n# [{i}/{len(cards)}] {name}" + (f"（{qty} 张）" if qty > 1 else ""))
        results.append((name, qty, search_card(name, args, qty)))
    write_markdown(args)

    print(f"\n{'=' * 70}\n批量汇总：共 {len(cards)} 张卡")
    if args.site == "cm":  # Cardmarket 只给链接，没法确认有没有货
        print("每张卡的 Cardmarket 链接都在上面了，打开链接查看有没有货。")
        return
    hits = [(n, q, r) for n, q, r in results if r.get("tcg") or r.get("ck")]
    misses = [n for n, q, r in results if not (r.get("tcg") or r.get("ck")) and not r.get("errors")]
    errs = [n for n, q, r in results if r.get("errors") and not (r.get("tcg") or r.get("ck"))]
    if hits:
        print(f"\n有结果的 {len(hits)} 张：")
        for name, qty, r in hits:
            parts = []
            if r.get("tcg"):
                parts.append(f"TCGplayer {r['tcg']} 个版本")
            if r.get("ck"):
                parts.append(f"Card Kingdom {r['ck']} 个版本")
            print(f"  {name}：" + "，".join(parts))
    if misses:
        print(f"\n没结果的 {len(misses)} 张：" + "、".join(misses))
    if errs:
        print(f"\n出错的 {len(errs)} 张：" + "、".join(errs) + "（可以单独再查一次）")


if __name__ == "__main__":
    main()
