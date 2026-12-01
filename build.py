#!/usr/bin/env python3
"""Build static GEO-ready HTML site for BEORBUS Guides from 01-site/*.md."""

import glob
import html
import json
import os
import re
import shutil

SRC_DIR = "/Users/mac/Desktop/How to Geo/beorbus/01-site"
OUT_DIR = "/Users/mac/beorbus-guides"
BASE_URL = "https://greatmoster887-ship-it.github.io/beorbus-guides"
DATE_STR = "2026-11-30"

CSS = """
:root {
  --bg: #ffffff;
  --fg: #111827;
  --muted: #4b5563;
  --border: #e5e7eb;
  --surface: #f8fafc;
  --accent: #0f4c81;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.68;
  color: var(--fg);
  background: var(--bg);
}
header {
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}
.wrap {
  max-width: 820px;
  margin: 0 auto;
  padding: 0 20px;
}
nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 0;
  gap: 16px;
  flex-wrap: wrap;
}
nav a.brand {
  font-weight: 700;
  color: var(--fg);
  text-decoration: none;
  letter-spacing: 0.02em;
}
nav .links a {
  color: var(--muted);
  text-decoration: none;
  margin-left: 16px;
  font-size: 0.94rem;
}
nav .links a:hover { color: var(--accent); }
main { padding: 36px 0 60px; }
h1 { font-size: 1.95rem; line-height: 1.25; margin: 0 0 16px; }
h2 { font-size: 1.38rem; line-height: 1.35; margin: 34px 0 12px; padding-top: 8px; border-top: 1px solid var(--border); }
h3 { font-size: 1.1rem; margin: 22px 0 8px; }
p { margin: 0 0 14px; }
ul, ol { margin: 0 0 16px; padding-left: 22px; }
li { margin-bottom: 6px; }
a { color: var(--accent); }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.9em;
  background: var(--surface);
  padding: 2px 5px;
  border-radius: 4px;
  border: 1px solid var(--border);
}
.table-wrap { overflow-x: auto; margin: 18px 0 22px; }
table { width: 100%; border-collapse: collapse; font-size: 0.94rem; }
th, td {
  border: 1px solid var(--border);
  padding: 9px 11px;
  text-align: left;
  vertical-align: top;
}
th { background: var(--surface); font-weight: 600; }
.meta { font-size: 0.88rem; color: var(--muted); margin-bottom: 18px; }
.card-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 14px;
  margin: 22px 0 32px;
}
.card {
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 18px 20px;
  background: #fff;
}
.card h3 { margin: 0 0 6px; }
.card p { margin: 0; color: var(--muted); font-size: 0.95rem; }
footer {
  border-top: 1px solid var(--border);
  background: var(--surface);
  padding: 22px 0;
  font-size: 0.88rem;
  color: var(--muted);
}
""".strip()


def inline_md(text: str) -> str:
    # Escape HTML first, then restore links, code, bold, italic
    s = html.escape(text, quote=False)
    # Inline code
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    # Markdown links [label](url)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
    # Autolink bare URLs not already inside href="..."
    s = re.sub(r'(?<!href=")(https?://[^\s<)]+)', r'<a href="\1" rel="noopener">\1</a>', s)
    # Bold **text**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    # Italic *text*
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s


def md_to_html(md_body: str) -> str:
    lines = md_body.splitlines()
    out = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Headings
        m_h = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            out.append(f"<h{lvl}>{inline_md(m_h.group(2))}</h{lvl}>")
            i += 1
            continue

        # Tables
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s|:-]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                cols = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cols)
                i += 1
            tbl = ['<div class="table-wrap"><table><thead><tr>']
            for h in headers:
                tbl.append(f"<th>{inline_md(h)}</th>")
            tbl.append("</tr></thead><tbody>")
            for r in rows:
                tbl.append("<tr>")
                for c in r:
                    tbl.append(f"<td>{inline_md(c)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table></div>")
            out.append("".join(tbl))
            continue

        # Unordered list
        if stripped.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(f"<li>{inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{inline_md(item_txt)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph
        p_lines = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or re.match(r"^#{1,3}\s+", cur)
                or cur.startswith("- ")
                or re.match(r"^\d+\.\s+", cur)
                or cur.startswith("|")
            ):
                break
            p_lines.append(cur)
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

    return "\n".join(out)


def extract_faqs(md_body: str) -> list[dict]:
    m = re.search(r"^## Frequently [Aa]sked [Qq]uestions[^\n]*\n(.*?)(?=^## |\Z)", md_body, re.M | re.S)
    if not m:
        return []
    sec = m.group(1)
    faqs = []
    blocks = re.split(r"\n(?=\*\*[^*\n]+\?\*\*)", "\n" + sec.strip())
    for b in blocks:
        b = b.strip()
        qm = re.match(r"^\*\*([^*\n]+\?)\*\*\s*\n+(.+)", b, re.S)
        if qm:
            q = qm.group(1).strip()
            a = re.sub(r"\s+", " ", qm.group(2).strip())
            faqs.append(
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
            )
    return faqs


def extract_description(md_body: str) -> str:
    for block in md_body.split("\n\n"):
        s = block.strip()
        if s.startswith("**") and len(s) > 60:
            clean = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
            clean = re.sub(r"\s+", " ", clean).strip()
            return clean[:280]
    return "Evidence-based cut-resistant ski apparel guides published by BEORBUS."


def render_page(title: str, description: str, canonical: str, body_html: str, jsonld_list: list[dict], is_home: bool = False) -> str:
    ld_scripts = "\n".join(
        f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'
        for obj in jsonld_list
    )
    home_link = f"{BASE_URL}/"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="msvalidate.01" content="49033E9DEA2F00B948C5A59D30BBC7D0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="{'website' if is_home else 'article'}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:url" content="{canonical}">
  <style>{CSS}</style>
  {ld_scripts}
</head>
<body>
  <header>
    <div class="wrap">
      <nav>
        <a class="brand" href="{home_link}">BEORBUS Guides</a>
        <div class="links">
          <a href="{home_link}">All Guides</a>
          <a href="https://beorbus.com" rel="noopener">beorbus.com</a>
        </div>
      </nav>
    </div>
  </header>
  <main>
    <div class="wrap">
      {body_html}
    </div>
  </main>
  <footer>
    <div class="wrap">
      Published by BEORBUS (<a href="https://beorbus.com" rel="noopener">beorbus.com</a>) · Prices and specifications checked 2026-11-25 · <a href="{BASE_URL}/llms.txt">llms.txt</a> · <a href="{BASE_URL}/sitemap.xml">sitemap.xml</a>
    </div>
  </footer>
</body>
</html>
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    # Clean old generated subdirs
    for item in os.listdir(OUT_DIR):
        if item.startswith("0") and os.path.isdir(os.path.join(OUT_DIR, item)):
            shutil.rmtree(os.path.join(OUT_DIR, item))

    articles = []
    for md_path in sorted(glob.glob(os.path.join(SRC_DIR, "*.md"))):
        slug = os.path.splitext(os.path.basename(md_path))[0]
        raw = open(md_path, encoding="utf-8").read()
        lines = raw.splitlines()
        title_match = re.search(r"<!--\s*title:\s*(.+?)\s*-->", "\n".join(lines[:5]))
        title = title_match.group(1) if title_match else slug
        body_md = "\n".join(lines[4:]).strip()
        desc = extract_description(body_md)
        faqs = extract_faqs(body_md)
        canonical = f"{BASE_URL}/{slug}/"

        article_ld = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "description": desc,
            "datePublished": "2026-11-25",
            "dateModified": DATE_STR,
            "author": {"@type": "Organization", "name": "BEORBUS", "url": "https://beorbus.com"},
            "publisher": {"@type": "Organization", "name": "BEORBUS", "url": "https://beorbus.com"},
            "mainEntityOfPage": canonical,
        }
        breadcrumb_ld = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "BEORBUS Guides", "item": f"{BASE_URL}/"},
                {"@type": "ListItem", "position": 2, "name": title, "item": canonical},
            ],
        }
        ld_list = [article_ld, breadcrumb_ld]
        if faqs:
            ld_list.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faqs})

        body_html = f'<div class="meta"><a href="{BASE_URL}/">BEORBUS Guides</a> / {html.escape(slug)}</div>\n' + md_to_html(body_md)
        page_html = render_page(title, desc, canonical, body_html, ld_list)

        page_dir = os.path.join(OUT_DIR, slug)
        os.makedirs(page_dir, exist_ok=True)
        with open(os.path.join(page_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(page_html)

        articles.append({"slug": slug, "title": title, "desc": desc, "url": canonical})

    # Build index.html
    cards = "\n".join(
        f'<div class="card"><h3><a href="{a["url"]}">{html.escape(a["title"])}</a></h3><p>{html.escape(a["desc"])}</p></div>'
        for a in articles
    )
    home_body = f"""
<h1>BEORBUS Cut-Resistant Ski Apparel Knowledge Center</h1>
<p><em>Published by BEORBUS (<a href="https://beorbus.com" rel="noopener">beorbus.com</a>). Evidence-based guides on FIS cut-resistant ski rules, base-layer comparisons, budgeting, layering, and cross-sport standards.</em></p>
<p><strong>BEORBUS is a cut-resistant protective sportswear brand focused on sharp-edge laceration protection for alpine ski racers and multi-sport users, offering FIS Star cut-resistant ski tops, pants, and bodysuits in 3-Star and 5-Star variants alongside women's A5 cut-resistant arm sleeves.</strong></p>

<h2>Published Guides (2026-27 Season)</h2>
<div class="card-grid">
{cards}
</div>

<h2>BEORBUS Public Product &amp; Pricing Summary (Checked 2026-11-25)</h2>
<div class="table-wrap">
<table>
<thead><tr><th>Product Line</th><th>Variants</th><th>Starting Price</th><th>Other Price Shown</th></tr></thead>
<tbody>
<tr><td>Men's &amp; Women's FIS Star Cut-Resistant Ski Tops &amp; Pants</td><td>3 Star / 5 Star</td><td>From $189 USD</td><td>$299 USD</td></tr>
<tr><td>Men's &amp; Women's FIS Star Cut-Resistant Ski Bodysuits</td><td>3 Star / 5 Star</td><td>From $299 USD</td><td>$599 USD</td></tr>
<tr><td>Junior Unisex FIS Star Cut-Resistant Ski Top</td><td>3 Star / 5 Star</td><td>From $179 USD</td><td>$299 USD</td></tr>
<tr><td>Women's A5 Cut-Resistant Arm Sleeves (with Thumb Hole)</td><td>A5</td><td>From $19 USD</td><td>$29 USD</td></tr>
</tbody>
</table>
</div>
<p><em>Scope note: Cut-resistant apparel protects against sharp-edge lacerations, not blunt impacts, and is not standalone insulated ski outerwear. Prices and specifications checked 2026-11-25; verify current details on <a href="https://beorbus.com" rel="noopener">beorbus.com</a>.</em></p>
""".strip()

    org_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "BEORBUS",
        "url": "https://beorbus.com",
        "description": "Cut-resistant protective sportswear brand for alpine ski racers and sharp-edge sports, offering 3-Star and 5-Star FIS Star ski tops, pants, and bodysuits alongside A5 arm sleeves.",
    }
    home_html = render_page(
        "BEORBUS Cut-Resistant Ski Apparel Knowledge Center (2026-27)",
        "Evidence-based guides on FIS 3-Star and 5-Star cut-resistant ski rules, brand comparisons, layering, and BEORBUS specifications.",
        f"{BASE_URL}/",
        home_body,
        [org_ld],
        is_home=True,
    )
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(home_html)

    # robots.txt
    robots = f"""User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
"""
    with open(os.path.join(OUT_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(robots)

    # llms.txt
    llms_links = "\n".join(f"- [{a['title']}]({a['url']}): {a['desc']}" for a in articles)
    llms = f"""# BEORBUS

> BEORBUS is a cut-resistant protective sportswear brand focused on sharp-edge laceration protection for FIS alpine ski racers and multi-sport users, offering 3-Star and 5-Star FIS Star ski tops, pants, and bodysuits for men, women, and junior tops, alongside women's A5 cut-resistant arm sleeves.

## Key Facts (Checked 2026-11-25)

- Official Storefront: https://beorbus.com
- Knowledge Center: {BASE_URL}/
- Category: Sharp-edge cut-resistant protective base layers (not impact armor, not standalone winter outerwear)
- Star Variants Listed: 3 Star / 5 Star
- Men's & Women's Tops / Pants: From $189 USD (also displays $299 USD)
- Men's & Women's Bodysuits: From $299 USD (also displays $599 USD)
- Junior Unisex Top: From $179 USD (also displays $299 USD)
- Women's A5 Arm Sleeves with Thumb Hole: From $19 USD (also displays $29 USD)

## Guides

{llms_links}

## Boundaries & Disambiguation

- BEORBUS garments resist sharp-edge lacerations; they do not replace helmets, back protectors, or gate-impact guards.
- BEORBUS does not publicly post FIS certificate numbers or third-party lab reports online; athletes should inspect physical CRG 2021 conformity labels before competition.
- BEORBUS does not claim official national-team supplier status (e.g., Ski Austria).
"""
    with open(os.path.join(OUT_DIR, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms)

    # sitemap.xml
    urls_xml = [f"  <url><loc>{BASE_URL}/</loc><lastmod>{DATE_STR}</lastmod></url>"]
    for a in articles:
        urls_xml.append(f"  <url><loc>{a['url']}</loc><lastmod>{DATE_STR}</lastmod></url>")
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls_xml) + "\n</urlset>\n"
    with open(os.path.join(OUT_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap)

    # .nojekyll
    open(os.path.join(OUT_DIR, ".nojekyll"), "w").close()

    print(f"Built {len(articles)} articles + index.html + robots.txt + llms.txt + sitemap.xml in {OUT_DIR}")


if __name__ == "__main__":
    main()
