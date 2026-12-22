#!/usr/bin/env python3
"""写真なしの一般公開版を public/ に生成する(標準ライブラリだけで動く)。

  python3 tools/build_public.py [公開先URL]

- トップ(site/index.html を写真なしに変換) + 施設ページ + 地域ページ + 確認方法 + 404 + サイトマップ
- 施設の内容は data/facilities.json のとおり。写真とその取得元は一切含めない。
- 「★最寄り」の印と車時間・起点の駅は作成者の生活圏に関わるため、公開版には出さない。
"""
import json
import math
import re
import shutil
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE, OUT = ROOT / "site", ROOT / "public"
BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://minimal0131.github.io/my-project/").rstrip("/") + "/"
REPORT = "https://github.com/minimal0131/my-project/issues/new"
UPDATED = "2026-12-22"
DATES = "2026年12月16日調査・12月22日更新"

LEVEL = {"official": "公式確認", "review": "口コミ", "timewindow": "時間帯条件"}
SAUNA = {"yes": "サウナあり", "no": "サウナなし", "paused": "サウナ休止中", "unknown": "サウナ未確認"}
VERDICT = {
    "official": "公式の情報で、タトゥー可と確認できた施設です。条件が付く場合があるので、下の根拠を読んでから出かけてください。",
    "review": "口コミや情報サイトではタトゥー可とされています。施設の公式発表ではないので、行く前に電話などで確認してください。",
    "timewindow": "決まった時間帯や条件でのみ、そのまま入れる施設です。下の根拠にある時間と条件を確認してください。",
}
# 3施設以上ある県は個別ページ、残りは1ページにまとめる
AREA_SLUG = {"東京都": "tokyo", "埼玉県": "saitama", "神奈川県": "kanagawa", "千葉県": "chiba",
             "群馬県": "gunma", "山梨県": "yamanashi", "長野県": "nagano"}
OTHER = ("other", "そのほかの地域")


def split_name(name):
    return re.match(r"^(.*?)\s*([※★].*)?$", name).groups()


def linkify(text):
    parts = re.split(r"(https?://[^\s／、]+)", text or "")
    return "".join(f'<a href="{escape(p)}" rel="noopener noreferrer">{escape(urlsplit(p).hostname)}</a>' if i % 2 else escape(p)
                   for i, p in enumerate(parts))


def km(a, b):
    r = math.pi / 180
    h = (math.sin((b["lat"] - a["lat"]) * r / 2) ** 2
         + math.cos(a["lat"] * r) * math.cos(b["lat"] * r) * math.sin((b["lng"] - a["lng"]) * r / 2) ** 2)
    return 12742 * math.asin(math.sqrt(h))


def area_of(f):
    slug = AREA_SLUG.get(f["prefecture"])
    return (slug, f["prefecture"]) if slug else OTHER


def ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"


def crumbs_ld(items):
    return ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": BASE + p} for i, (n, p) in enumerate(items, 1)]})


def head_meta(title, desc, path):
    return (f'<link rel="canonical" href="{BASE}{path}">\n<meta property="og:type" content="website">\n'
            f'<meta property="og:site_name" content="銭湯MAP">\n<meta property="og:title" content="{escape(title)}">\n'
            f'<meta property="og:description" content="{escape(desc)}">\n<meta property="og:url" content="{BASE}{path}">\n'
            f'<meta property="og:image" content="{BASE}og.png">\n<meta name="twitter:card" content="summary_large_image">\n')


def foot(up):
    return f"""<footer class="foot">
  <p>料金・サウナの有無・定休日は{DATES}時点のものです。口コミの施設は公式発表ではありません。施設の方針・料金・定休日・設備は変わることがあるので、遠出の前は公式情報で再確認してください。</p>
  <p class="foot-links"><a href="{up}">一覧と地図</a><a href="{up}about/">確認方法とこのサイトについて</a><a href="{REPORT}" rel="noopener noreferrer">間違いを知らせる</a></p>
</footer>"""


def page(path, title, desc, crumbs, body, extra="", up=None):
    up = "../" * path.count("/") if up is None else up
    trail = "".join(f'<li><a href="{up}{p}">{escape(n)}</a></li>' for n, p in crumbs[:-1]) + f'<li aria-current="page">{escape(crumbs[-1][0])}</li>'
    html = f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<meta name="theme-color" content="#2b2621">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}touch-icon.png">
<link rel="stylesheet" href="{up}css/style.css">
<link rel="stylesheet" href="{up}css/public.css">
{extra}</head>
<body class="sub">
<header class="top"><a href="{up}">銭湯MAP</a></header>
<main class="doc">
<nav aria-label="現在位置"><ol class="crumbs">{trail}</ol></nav>
{body}
</main>
{foot(up)}
</body>
</html>
"""
    out = OUT / path / "index.html" if not path.endswith(".html") else OUT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, "utf-8")


def badges(f):
    note = f"（{escape(f['saunaNote'])}）" if f.get("saunaNote") else ""
    return (f'<p class="badges"><span class="level"><span class="mark {f["category"]}"></span>{LEVEL[f["category"]]}</span>'
            f'<span class="sauna {f["sauna"]}">{SAUNA[f["sauna"]]}{note}</span></p>')


def closed(f):
    return f.get("closed") or ("特徴欄に記載" if "休" in f["features"] else "記載なし")


def spot(f, everyone):
    name, tag = split_name(f["name"])
    slug, area = area_of(f)
    path = f"spot/{f['id']}/"
    same = sum(split_name(g["name"])[0] == name for g in everyone) > 1
    where = "（" + re.search(r"([^市区町村]+[市区町村])", f["address"].removeprefix(f["prefecture"]))[1] + "）" if same else ""
    title = f"{name}{where}はタトゥーOK？根拠・料金・定休日｜銭湯MAP"
    desc = f"{name}（{f['address']}）のタトゥー可否。{LEVEL[f['category']]}。料金は{f['priceText']}、{SAUNA[f['sauna']]}。{DATES}。"
    maps = "https://www.google.com/maps/search/?api=1&query=" + quote(f"{name} {f['address']}")
    link = f.get("website") or f.get("reference")
    site = f'<a href="{escape(link)}" rel="noopener noreferrer">{"公式サイト" if f.get("website") else "参考サイト"}</a>' if link else ""
    near = sorted((g for g in everyone if g is not f), key=lambda g: km(f, g))[:4]
    near = [g for g in near if km(f, g) <= 60]
    near_html = "".join(f'<li><a href="../{g["id"]}/">{escape(split_name(g["name"])[0])}</a><span>{LEVEL[g["category"]]}・直線{km(f, g):.1f}km</span></li>' for g in near)
    recheck = '<p class="basis"><b>要確認</b>料金・定休日は公式情報で確認できていません</p>' if f.get("recheck") else ""
    body = f"""<h1>{escape(name)}{f"<small>{escape(tag)}</small>" if tag else ""}</h1>
<p class="address">{escape(f["address"])}</p>
{badges(f)}
<section class="verdict">
<h2>タトゥーは？</h2>
<p>{VERDICT[f["category"]]}</p>
<p class="ground"><b>根拠</b>{linkify(f["basis"])}</p>
</section>
<dl class="facts">
<div><dt>料金</dt><dd>{escape(f["priceText"])}</dd></div>
<div><dt>定休日</dt><dd{' class="long"' if len(closed(f)) > 14 else ""}>{escape(closed(f))}</dd></div>
</dl>
<p class="text">{linkify(f["features"])}</p>
{recheck}
<p class="actions">{site}<a href="{maps}" rel="noopener noreferrer">Googleマップで開く</a><a href="../../#{f["id"]}">このサイトの地図で見る</a></p>
<p class="dim">{DATES}時点の情報です。変わっていたら<a href="{REPORT}?title={quote(name + 'の情報について')}" rel="noopener noreferrer">知らせてください</a>。</p>
""" + (f'<section><h2>近くの施設</h2><ul class="rows">{near_html}</ul></section>' if near else "")
    crumbs = [("銭湯MAP", ""), (area, f"area/{slug}/"), (name, path)]
    biz = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": name,
           "address": {"@type": "PostalAddress", "addressCountry": "JP", "addressRegion": f["prefecture"],
                       "streetAddress": f["address"].removeprefix(f["prefecture"])},
           "geo": {"@type": "GeoCoordinates", "latitude": f["lat"], "longitude": f["lng"]}}
    if f.get("website"):
        biz["url"] = f["website"]
    page(path, title, desc, crumbs, body, head_meta(title, desc, path) + crumbs_ld(crumbs) + ld(biz))
    return path


def area_page(slug, area, spots):
    path = f"area/{slug}/"
    n = {k: sum(f["category"] == k for f in spots) for k in LEVEL}
    counts = "、".join(f"{LEVEL[k]}{v}件" for k, v in n.items() if v)
    title = f"{area}のタトゥーOKとされる銭湯・日帰り温泉{len(spots)}件｜銭湯MAP"
    desc = f"{area}でタトゥーOKとされる銭湯・日帰り温泉{len(spots)}件（{counts}）。根拠・料金・定休日・サウナの有無つき。{DATES}。"
    body = f"<h1>{area}のタトゥーOKとされる銭湯・日帰り温泉</h1>\n<p>{len(spots)}件（{counts}）。確度の高い順、同じ確度では住所の順に並べています。</p>\n"
    for k in ("official", "timewindow", "review"):
        group = sorted((f for f in spots if f["category"] == k), key=lambda f: f["address"])
        if not group:
            continue
        rows = "".join(
            f'<li><a href="../../spot/{f["id"]}/">{escape(split_name(f["name"])[0])}</a>'
            f'<span>{escape(f["address"])}</span><span>{escape(f["priceText"])}・{escape(closed(f))}・{SAUNA[f["sauna"]]}</span>'
            f'<span class="why">{linkify(f["basis"])}</span></li>' for f in group)
        body += f'<section><h2><span class="mark {k}"></span>{LEVEL[k]} {len(group)}件</h2>\n<p class="dim">{VERDICT[k].split("。")[0]}。</p>\n<ul class="rows wide">{rows}</ul></section>\n'
    crumbs = [("銭湯MAP", ""), (area, path)]
    page(path, title, desc, crumbs, body, head_meta(title, desc, path) + crumbs_ld(crumbs))
    return path


def about(total):
    title, path = "確認方法とこのサイトについて｜銭湯MAP", "about/"
    desc = "銭湯MAPがタトゥー可否をどう確認し、どう表示しているか。運営方針、位置情報の扱い、間違いの連絡先。"
    body = f"""<h1>確認方法とこのサイトについて</h1>
<p>銭湯MAPは、タトゥーがあっても入れるとされる銭湯・日帰り温泉{total}件をまとめた、個人による非営利のサイトです。広告もアフィリエイトもなく、施設から掲載料を受け取っていません。各施設や浴場組合の公式サイトではありません。</p>
<h2>確認の強さは3段階</h2>
<ul class="levels">
<li><span class="level"><span class="mark official"></span>公式確認</span>施設の公式サイト・公式FAQ等で、タトゥー可を確認できた施設。浴場組合や系列店の共通案内が根拠の場合は、その旨を根拠に書いています。</li>
<li><span class="level"><span class="mark review"></span>口コミ</span>公式発表はないが、施設に確認済みのタトゥーOKリスト、温泉情報サイトの「タトゥー可」掲載、実際に入れた人の口コミで可とされている施設。</li>
<li><span class="level"><span class="mark timewindow"></span>時間帯条件</span>決まった時間帯だけそのまま入れる施設。</li>
</ul>
<p>シールで隠す条件の施設と、個室のみの施設は載せていません。</p>
<h2>情報の時点</h2>
<p>料金・サウナの有無・定休日は{DATES}時点のものです。公式情報で確認できなかった施設には「要確認」と付けています。施設の方針は予告なく変わります。入場をお約束するものではないので、行く前に施設へ確認してください。</p>
<h2>間違いの連絡、施設の方へ</h2>
<p>誤りの指摘、情報の更新、掲載をやめてほしいというご連絡は、<a href="{REPORT}" rel="noopener noreferrer">GitHubの連絡フォーム</a>からお願いします（GitHubのアカウントが必要で、内容は公開されます）。</p>
<h2>位置情報とプライバシー</h2>
<p>「現在地から近い順」を選んだときだけ位置情報を使います。計算はお使いの端末の中で行い、このサイトには送られません。施設ページから戻ったときに並び順を保つため、取得した位置を開いているタブの履歴にだけ残します。Cookieやアクセス解析は使っていません。ただし地図を開くと、表示範囲の地図画像を国土地理院のサーバーから読み込みます。サイトを配信しているGitHubも、接続元のIPアドレスを記録する場合があります。</p>
<h2>出典</h2>
<p>地図は<a href="https://maps.gsi.go.jp/development/ichiran.html" rel="noopener noreferrer">地理院タイル</a>、都道府県界は地球地図日本（国土地理院）を加工したものです。題字はYuji Syuku（SIL Open Font License 1.1）です。</p>"""
    crumbs = [("銭湯MAP", ""), ("確認方法とこのサイトについて", path)]
    page(path, title, desc, crumbs, body, head_meta(title, desc, path) + crumbs_ld(crumbs))
    return path


def home(areas, total):
    def swap(html, old, new):
        assert html.count(old) == 1, f"index.html に想定の記述が見つからない: {old[:40]}"
        return html.replace(old, new)

    html = (SITE / "index.html").read_text("utf-8")
    title = "タトゥーOKとされる銭湯・日帰り温泉マップ｜銭湯MAP"
    desc = f"タトゥーOKとされる銭湯・日帰り温泉{total}件を、根拠・料金・サウナの有無・地図で探せる非営利のサイト。公式確認・口コミ・時間帯条件の確認レベル付き。"
    html = swap(html, "<title>銭湯MAP</title>", f"<title>{title}</title>")
    html = re.sub(r'<meta name="description" content="[^"]*">\n', f'<meta name="description" content="{desc}">\n' + head_meta(title, desc, "")
                  + ld({"@context": "https://schema.org", "@type": "WebSite", "name": "銭湯MAP", "url": BASE}).replace("\\", "\\\\"), html, count=1)
    html = swap(html, "icon.webp", "touch-icon.png")
    html = swap(html, '<link rel="stylesheet" href="css/style.css">', '<link rel="stylesheet" href="css/style.css">\n<link rel="stylesheet" href="css/public.css">')
    html = re.sub(r'\n<dialog class="viewer".*?</dialog>', "", html, flags=re.S)
    html = swap(html, "施設一覧の表示にはJavaScriptが必要です。", "絞り込みと地図にはJavaScriptが必要です。施設はページ下部の地域一覧からも見られます。")
    html = swap(html, '<option value="near">朝霞駅から近い順</option>', '<option value="level">確度の高い順</option>')
    html = swap(html, '    <p class="error" id="error"', '    <p class="nearby" id="nearby"><button type="button" class="solid">現在地から近い順に並べる</button></p>\n    <p class="error" id="error"')
    links = "".join(f'<li><a href="area/{s}/">{a}</a><span>{n}件</span></li>' for s, a, n in areas)
    i = html.index('<footer class="foot">')
    j = html.index("</footer>", i) + len("</footer>")
    return html[:i] + f'<nav class="areas" aria-labelledby="areas-title"><h2 id="areas-title">地域から探す</h2><ul>{links}</ul></nav>\n\n' + foot("./") + html[j:]


def main():
    data = json.loads((ROOT / "data/facilities.json").read_text("utf-8"))
    for f in data:
        for key in ("images", "driveMin", "driveKm"):
            f.pop(key)
        f["name"] = re.sub(r"\s*★最寄り$", "", f["name"])
        f["features"] = f.get("features") or ""
    if OUT.exists():
        shutil.rmtree(OUT)  # 生成物だけのフォルダ
    shutil.copytree(SITE, OUT, ignore=shutil.ignore_patterns("assets", "thumbs", "data.js", "index.html", "icon.webp"))
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in data)
    (OUT / "js/data.js").write_text(f"window.FACILITIES=[\n{body}\n];\n", "utf-8")

    groups = {}
    for f in data:
        groups.setdefault(area_of(f), []).append(f)
    order = sorted(groups.items(), key=lambda g: (g[0] == OTHER, -len(g[1])))
    paths = ["", about(len(data))]
    paths += [area_page(s, a, spots) for (s, a), spots in order]
    paths += [spot(f, data) for f in data]
    (OUT / "index.html").write_text(home([(s, a, len(v)) for (s, a), v in order], len(data)), "utf-8")
    page("404.html", "ページが見つかりません｜銭湯MAP", "ページが見つかりません。", [("銭湯MAP", ""), ("見つかりません", "")],
         f'<h1>ページが見つかりません</h1>\n<p>移動したか、掲載をやめた施設かもしれません。</p>\n<p class="actions"><a href="{urlsplit(BASE).path}">一覧と地図へ</a></p>',
         '<meta name="robots" content="noindex">\n', up=urlsplit(BASE).path)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{UPDATED}</lastmod></url>\n" for p in paths) + "</urlset>\n", "utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", "utf-8")
    (OUT / ".nojekyll").touch()
    for p in [*OUT.rglob("*.html"), *OUT.rglob("*.js")]:
        text = p.read_text("utf-8")
        assert not re.search(r"朝霞駅|最寄り|drive(Min|Km)\"|35\.79703", text), f"公開しない情報が残っている: {p}"
    print(f"{len(data)}施設 / {len(paths)}ページ → {OUT} ({BASE})")


if __name__ == "__main__":
    main()
