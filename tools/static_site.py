"""Static, crawlable HTML for search engines and AI answer engines (SEO + GEO).

The gallery itself is rendered by JavaScript (assets/app.js). Crawlers such as GPTBot, ClaudeBot and
PerplexityBot do not run JavaScript, so this script writes the same catalogue as plain HTML:

- index.html     : the block between <!-- prerender:start/end --> (about, how to cite, sections, key creators,
                   latest update, salient works, every creator) and the JSON-LD between <!-- jsonld:start/end -->.
                   app.js removes the block on load, so the interactive gallery looks exactly as before.
- creators/<id>/ : one static page per creator with every work (title, year, video, idea, technique, exercise).
- sitemap.xml    : every public HTML page; lastmod only moves when a page's content changes.
- llms-full.txt  : the full English catalogue (same text as inspire.md).

Run by tools/build_data.py after every build; can also be run alone from data/entries.json:
    python3 tools/static_site.py
"""
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from markdown_export import IX, PLAT, SITE  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NAME = "Reality Design Inspire"
LAB = {"@type": "Organization", "@id": "https://reality.design/#org", "name": "Reality Design Lab", "url": "https://reality.design"}
OG_IMAGE = f"{SITE}/assets/og.png"
LINK_NAMES = {"site": "Website", "x": "X", "youtube": "YouTube", "vimeo": "Vimeo", "github": "GitHub", "instagram": "Instagram"}
e = html.escape


def cite(generated: str) -> str:
    return f"Reality Design Lab. {NAME}: Thirty years of augmented-reality ideas. {SITE}/ (updated {generated})."


def about(data: dict) -> str:
    years = [int(w["year"]) for w in data["works"] if str(w.get("year", "")).isdigit()]
    return (f"{NAME} is a bilingual (English / Chinese) catalogue of augmented-reality creators and their AR work, "
            f"built by Reality Design Lab as idea material for teaching. It lists {len(data['works'])} works by "
            f"{len(data['creators'])} creators, from {min(years)} to {max(years)}, from the first pioneers to today. "
            "Every work has a playable video, its core idea, the key technique behind it and a classroom exercise. "
            "Starting from two seed creators (Zach Lieberman and Ian Curtis), researchers followed collaborators, "
            "students and admirers from one creator to the next across X, Vimeo, YouTube, lab pages and festival archives. "
            f"Last updated {data['generated']}.")


def creator_url(cid: str) -> str:
    return f"{SITE}/creators/{cid}/"


def work_link(w: dict) -> str:
    return f"/creators/{w['creator_ids'][0]}/#{w['id']}"


def who(w: dict, names: dict) -> str:
    return ", ".join(f'<a href="/creators/{c}/">{e(names.get(c, c))}</a>' for c in w["creator_ids"])


def year(w: dict) -> str:
    return f" ({e(str(w['year']))})" if w.get("year") else ""


def jsonld(obj) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"


def head_meta(title: str, desc: str, url: str, og_type: str = "website") -> str:
    """Canonical, Open Graph and Twitter tags shared by every page."""
    return "\n".join([
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{NAME}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{OG_IMAGE}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{NAME}: Thirty years of seeing more. Augmented-reality ideas by Reality Design Lab.">',
        '<meta property="og:locale" content="en_US">',
        '<meta property="og:locale:alternate" content="zh_CN">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{OG_IMAGE}">',
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="icon" href="/favicon.png" type="image/png" sizes="72x72">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
    ])


# ---------------------------------------------------------------- index.html

def index_jsonld(data: dict) -> str:
    keys = data.get("keys", {}).get("creators", [])
    names = {c["id"]: c["name"] for c in data["creators"]}
    desc = about(data)
    return jsonld({"@context": "https://schema.org", "@graph": [
        LAB,
        {"@type": "WebSite", "@id": f"{SITE}/#website", "url": f"{SITE}/", "name": NAME,
         "description": desc, "inLanguage": ["en", "zh-Hans"], "publisher": {"@id": LAB["@id"]}},
        {"@type": "CollectionPage", "@id": f"{SITE}/#page", "url": f"{SITE}/", "name": f"{NAME}: Thirty years of augmented-reality ideas",
         "isPartOf": {"@id": f"{SITE}/#website"}, "about": "Augmented reality", "inLanguage": ["en", "zh-Hans"],
         "dateModified": data["generated"], "primaryImageOfPage": OG_IMAGE, "mainEntity": {"@id": f"{SITE}/#dataset"},
         "hasPart": {"@type": "ItemList", "name": "Key creators", "numberOfItems": len(keys), "itemListElement": [
             {"@type": "ListItem", "position": i, "name": k.get("name") or names.get(k["creator_ids"][0], k["id"]),
              "url": creator_url(k["creator_ids"][0])} for i, k in enumerate(keys, 1)]}},
        {"@type": "Dataset", "@id": f"{SITE}/#dataset", "name": NAME, "url": f"{SITE}/", "description": desc,
         "creator": {"@id": LAB["@id"]}, "publisher": {"@id": LAB["@id"]}, "dateModified": data["generated"],
         "inLanguage": ["en", "zh-Hans"], "isAccessibleForFree": True,
         "keywords": ["augmented reality", "AR", "mixed reality", "interaction design", "creative coding", "AR design education"],
         "citation": cite(data["generated"]),
         "variableMeasured": ["title", "creator", "year", "video", "idea", "technique", "classroom exercise", "interaction type", "platform"],
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{SITE}/data/entries.json"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/inspire.md", "inLanguage": "en"},
             {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": f"{SITE}/inspire.zh.md", "inLanguage": "zh-Hans"},
         ]},
    ]})


def index_prerender(data: dict) -> str:
    names = {c["id"]: c["name"] for c in data["creators"]}
    works = data["works"]
    by_id = {w["id"]: w for w in works}
    count = lambda f: sum(bool(w.get(f)) for w in works)  # noqa: E731
    out = ['<div id="prerender" class="prerender">',
           '<section id="about" aria-labelledby="about-h">',
           f'<h2 id="about-h">About {NAME}</h2>',
           f"<p>{e(about(data))}</p>",
           '<p lang="zh-Hans">Reality Design Inspire 是 Reality Design Lab 整理的增强现实（AR）创作者与作品目录，中英双语，'
           f"作为教学的点子库：收录 {len(data['creators'])} 位创作者的 {len(works)} 件作品，每件都有可播放的视频、核心点子、关键技术和一个课堂练习。</p>",
           f'<p id="cite"><strong>How to cite:</strong> {e(cite(data["generated"]))}</p>',
           f'<p>Full text for AI assistants: <a href="/llms.txt">llms.txt</a> · <a href="/inspire.md">inspire.md</a> (English) · '
           f'<a href="/inspire.zh.md">inspire.zh.md</a> (中文) · <a href="/data/entries.json">entries.json</a>.</p>',
           "</section>",
           '<section id="sections" aria-labelledby="sections-h"><h2 id="sections-h">What is inside</h2><ul>',
           f"<li><strong>Key Creators</strong>: {len(data.get('keys', {}).get('creators', []))} creators in four groups, each with a guided tour of highlight works and a curator's note.</li>",
           f"<li><strong>What's New</strong>: the latest updates, newest first, each with every work it added.</li>",
           f"<li><strong>Salient</strong>: {count('salient')} simple works where the concept jumps out: one idea, minimal means, understood in seconds.</li>",
           f"<li><strong>AI × AR</strong>: {count('ai_cat')} works where AI is central to the idea, in {len(data.get('ai_categories', []))} categories.</li>",
           f"<li><strong>Visual Effects</strong>: {count('vfx_cat')} real-time effects from the Unity VFX community, {count('code_url')} works with source code.</li>",
           f"<li><strong>Related Art</strong>: {count('related_cat')} works that are not AR but inspire AR, in {len(data.get('related_categories', []))} categories.</li>",
           f"<li><strong>Works</strong> and <strong>Creators</strong>: all {len(works)} works and {len(data['creators'])} creators, filterable by 15 interaction types, platform and era.</li>",
           "</ul></section>"]

    keys = data.get("keys", {})
    out += ['<section id="key-creators" aria-labelledby="key-creators-h"><h2 id="key-creators-h">Key creators</h2>']
    for g in keys.get("groups", []):
        out += [f'<h3 id="group-{e(g["id"])}">{e(g["en"])} <span lang="zh-Hans">{e(g["zh"])}</span></h3>', f"<p>{e(g.get('desc_en', ''))}</p>"]
        for k in [k for k in keys.get("creators", []) if k["group"] == g["id"]]:
            cid = k["creator_ids"][0]
            out += [f'<article id="key-{e(k["id"])}"><h4><a href="/creators/{cid}/">{e(k.get("name") or names.get(cid, cid))}</a></h4>',
                    f"<p>{e(k['tagline_en'])} <span lang=\"zh-Hans\">{e(k['tagline_zh'])}</span></p>", "<ol>"]
            for h in k["highlights"]:
                w = by_id.get(h["work"])
                if w:
                    out.append(f'<li><a href="{work_link(w)}">{e(w["title"])}</a>{year(w)}: {e(h["note_en"])}</li>')
            out += ["</ol></article>"]
    out.append("</section>")

    if data.get("updates"):
        u = data["updates"][0]
        new = [w for w in works if w.get("added") == u["date"]]
        out += [f'<section id="new" aria-labelledby="new-h"><h2 id="new-h">What\'s new: {e(u["title_en"])}</h2>',
                f"<p>{e(u.get('note_en', ''))}</p><ul>"]
        out += [f'<li><a href="{work_link(w)}">{e(w["title"])}</a> by {who(w, names)}{year(w)}</li>' for w in new]
        out.append("</ul></section>")

    sal = [w for w in works if w.get("salient")]
    if sal:
        out += ['<section id="salient" aria-labelledby="salient-h"><h2 id="salient-h">Salient works</h2>',
                "<p>Simple works where the concept jumps out: one idea, minimal means, understood in seconds.</p>"]
        for c in data.get("salient_categories", []):
            group = [w for w in sal if w["salient"].get("cat") == c["id"]]
            if group:
                out += [f'<h3 id="salient-{e(c["id"])}">{e(c["en"])}</h3><ul>']
                out += [f'<li><a href="{work_link(w)}">{e(w["title"])}</a> by {who(w, names)}{year(w)}: {e(w["salient"].get("why_en", ""))}</li>' for w in group]
                out.append("</ul>")
        out.append("</section>")

    out += ['<section id="creators" aria-labelledby="creators-h">',
            f'<h2 id="creators-h">All {len(data["creators"])} creators</h2><ul>']
    for c in sorted(data["creators"], key=lambda c: c["name"].lower()):
        out.append(f'<li><a href="/creators/{c["id"]}/">{e(c["name"])}</a>: {e(c.get("role", ""))} ({c.get("work_count", 0)} works)</li>')
    out += ["</ul></section>", "</div>"]
    return "\n".join(out)


def patch_index(data: dict) -> None:
    path = ROOT / "index.html"
    text = path.read_text()
    for name, body in (("prerender", index_prerender(data)), ("jsonld", index_jsonld(data))):
        text, n = re.subn(rf"<!-- {name}:start -->.*?<!-- {name}:end -->",
                          lambda _m, b=body, nm=name: f"<!-- {nm}:start -->\n{b}\n<!-- {nm}:end -->", text, flags=re.S)
        if not n:
            raise SystemExit(f"index.html is missing the <!-- {name}:start --> / <!-- {name}:end --> markers")
    path.write_text(text)


# ---------------------------------------------------------------- creators/<id>/

def labels(keys: list, table: dict) -> str:
    return ", ".join(table.get(k, (k, k))[0] for k in keys)


def work_html(w: dict, names: dict) -> str:
    tech = ", ".join([labels(w.get("platform", []), PLAT)] * bool(w.get("platform")) + list(w.get("tech", [])))
    rows = [
        ("Creators", who(w, names)),
        ("Year", e(str(w.get("year", "")))),
        ("Video", f'<a href="{e(w["video"]["url"])}" rel="nofollow noopener">{e(w["video"]["url"])}</a>'),
        ("Source code", f'<a href="{e(w["code_url"])}" rel="nofollow noopener">{e(w["code_url"])}</a>' if w.get("code_url") else ""),
        ("Interaction", e(labels(w.get("interaction", []), IX))),
        ("Platform &amp; tech", e(tech)),
        ("Idea", e(w.get("idea_en", ""))),
        ("What it is", e(w.get("description", ""))),
        ("Technique", e(w.get("technique", ""))),
        ("Try it", e(w.get("exercise_en", ""))),
    ]
    zh = [("创意点子", w.get("idea_zh")), ("作品内容", w.get("description_zh"))]
    return "\n".join([
        f'<article class="work" id="{e(w["id"])}">',
        f'<h3><a href="#{e(w["id"])}">{e(w["title"])}</a>{year(w)}</h3>',
        "<dl>" + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows if v) + "</dl>",
        '<dl lang="zh-Hans">' + "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in zh if v) + "</dl>",
        f'<p class="open"><a href="/#w={e(w["id"])}">Watch in the gallery →</a></p>',
        "</article>",
    ])


def creator_page(c: dict, works: list, data: dict, names: dict) -> str:
    url = creator_url(c["id"])
    n = len(works)
    title = f"{c['name']}: AR works | {NAME}"
    desc = f"{n} augmented-reality work{'s' * (n != 1)} by {c['name']}" + (f", {c['role']}" if c.get("role") else "") + \
        ", each with a video, the core idea, the key technique and a classroom exercise."
    if len(desc) > 200:
        desc = desc[:197].rsplit(" ", 1)[0] + "…"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url, "url": url, "name": title, "description": desc,
         "isPartOf": {"@type": "WebSite", "@id": f"{SITE}/#website", "name": NAME, "url": f"{SITE}/"},
         "publisher": LAB, "inLanguage": ["en", "zh-Hans"], "primaryImageOfPage": OG_IMAGE,
         "about": {"name": c["name"], "description": c.get("role", ""),
                   "sameAs": [v for v in c.get("links", {}).values() if v]},
         "mainEntity": {"@type": "ItemList", "numberOfItems": n, "itemListElement": [
             {"@type": "ListItem", "position": i, "item": {
                 "@type": "CreativeWork", "@id": f"{url}#{w['id']}", "url": f"{url}#{w['id']}", "name": w["title"],
                 **({"dateCreated": str(w["year"])} if w.get("year") else {}),
                 "creator": [{"name": names.get(x, x), "url": creator_url(x)} for x in w["creator_ids"]],
                 "description": w.get("idea_en") or w.get("description", ""),
                 "sameAs": w["video"]["url"],
                 **({"thumbnailUrl": w["video"]["thumbnail"]} if w["video"].get("thumbnail") else {}),
             }} for i, w in enumerate(works, 1)]}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Creators", "item": f"{SITE}/#creators"},
            {"@type": "ListItem", "position": 3, "name": c["name"], "item": url}]},
    ]}
    links = [f'<a href="{e(v)}" rel="nofollow noopener">{LINK_NAMES.get(k, k)}</a>' for k, v in c.get("links", {}).items() if v]
    conn = [f'<a href="/creators/{x}/">{e(names[x])}</a>' for x in c.get("connected_to", []) if x in names]
    via = c.get("discovered_via")
    body = [
        '<header class="s-head">',
        '<a class="brand" href="https://reality.design" aria-label="reality design lab"><span class="brand__name">reality design lab</span>'
        '<span class="brand__tag">design new realities</span></a>',
        f'<nav class="s-crumbs mono" aria-label="Breadcrumb"><a href="/">{NAME}</a> › <a href="/#creators">Creators</a> › {e(c["name"])}</nav>',
        "</header>",
        '<main class="s-main">',
        f"<h1>{e(c['name'])}</h1>",
        f'<p class="s-role">{e(c.get("role", ""))}' + (f" · {e(c['based'])}" if c.get("based") else "") + "</p>",
        f'<p class="s-role" lang="zh-Hans">{e(c.get("role_zh", ""))}' + (f" · {e(c['based_zh'])}" if c.get("based_zh") else "") + "</p>",
        '<section id="about" aria-labelledby="about-h"><h2 id="about-h">About</h2>',
        f"<p>{e(c.get('bio', ''))}</p>" if c.get("bio") else "",
        f"<p><strong>Why it matters:</strong> {e(c['why'])}</p>" if c.get("why") else "",
        f'<p lang="zh-Hans">{e(c.get("bio_zh", ""))}</p>' if c.get("bio_zh") else "",
        f'<p lang="zh-Hans"><strong>策展说明：</strong>{e(c["why_zh"])}</p>' if c.get("why_zh") else "",
        f"<p><strong>Links:</strong> {' · '.join(links)}</p>" if links else "",
        f"<p><strong>Connected to:</strong> {', '.join(conn)}</p>" if conn else "",
        f'<p><strong>Found via:</strong> <a href="/creators/{via}/">{e(names[via])}</a></p>' if via in names and via != c["id"] else "",
        f'<p><a href="/#view=works&amp;c={e(c["id"])}">Open {e(c["name"])} in the interactive gallery →</a></p>',
        "</section>",
        f'<section id="works" aria-labelledby="works-h"><h2 id="works-h">Works ({n})</h2>',
        "\n".join(work_html(w, names) for w in works),
        "</section>",
        "</main>",
        '<footer class="s-foot mono">',
        f'<p id="cite"><strong>How to cite:</strong> Reality Design Lab. “{e(c["name"])}”. In {NAME}. {url}</p>',
        "<p>Videos are linked from YouTube, Vimeo, X and creators' sites. All rights belong to the creators.</p>",
        f'<p>For AI: <a href="/llms.txt">llms.txt</a> · <a href="/inspire.md">inspire.md</a> · <a href="/inspire.zh.md">inspire.zh.md</a></p>',
        "</footer>",
    ]
    return "\n".join([
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<!-- Google Analytics -->',
        '<script async src="https://www.googletagmanager.com/gtag/js?id=G-BSL50VV70X"></script>',
        "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());gtag('config','G-BSL50VV70X');</script>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(desc)}">',
        head_meta(title, desc, url, "profile"),
        '<link rel="stylesheet" href="/assets/app.css">',
        '<link rel="stylesheet" href="/assets/static.css">',
        jsonld(ld),
        "</head>",
        '<body class="static">',
        *[x for x in body if x],
        "</body>",
        "</html>",
        "",
    ])


def write_creator_pages(data: dict) -> dict:
    """Write creators/<id>/index.html; return {url: html} for the sitemap."""
    names = {c["id"]: c["name"] for c in data["creators"]}
    by_creator: dict = {}
    for w in data["works"]:
        for cid in w["creator_ids"]:
            by_creator.setdefault(cid, []).append(w)
    base = ROOT / "creators"
    base.mkdir(exist_ok=True)
    keep, pages = set(), {}
    for c in data["creators"]:
        works = sorted(by_creator.get(c["id"], []), key=lambda w: (-(int(w["year"]) if str(w.get("year", "")).isdigit() else 0), w["title"]))
        if not works:
            continue
        page = creator_page(c, works, data, names)
        d = base / c["id"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page)
        keep.add(c["id"])
        pages[creator_url(c["id"])] = page
    for d in base.iterdir():  # creators merged or dropped since the last build
        if d.is_dir() and d.name not in keep:
            shutil.rmtree(d)
    return pages


# ---------------------------------------------------------------- sitemap, llms-full

def write_sitemap(pages: dict, generated: str) -> None:
    """lastmod moves to the build date only for pages whose content changed since the last sitemap."""
    path = ROOT / "sitemap.xml"
    old = {}
    if path.exists():
        for loc, lastmod, digest in re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod><!--(\w+)-->", path.read_text()):
            old[html.unescape(loc)] = (lastmod, digest)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, page in pages.items():
        digest = hashlib.sha1(page.encode()).hexdigest()[:12]
        prev = old.get(url)
        lastmod = prev[0] if prev and prev[1] == digest and prev[0] else generated
        lines.append(f"<url><loc>{e(url)}</loc><lastmod>{lastmod}</lastmod><!--{digest}--></url>")
    lines.append("</urlset>")
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    data = json.loads((ROOT / "data" / "entries.json").read_text())
    patch_index(data)
    pages = {f"{SITE}/": (ROOT / "index.html").read_text()}
    pages.update(write_creator_pages(data))
    write_sitemap(pages, data["generated"])
    if (ROOT / "inspire.md").exists():
        (ROOT / "llms-full.txt").write_text((ROOT / "inspire.md").read_text())
    print(f"static_site: index.html + {len(pages) - 1} creator pages, sitemap.xml ({len(pages)} URLs), llms-full.txt")


if __name__ == "__main__":
    main()
