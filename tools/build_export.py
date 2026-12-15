"""Genera gli output di migrazione a partire da content.json (prodotto da crawl_makerstation.py).

Uso: python -I tools/build_export.py <content.json> <cartella_legacy> <cartella_export>

Output:
  makerstation-wordpress.xml   file WXR per Strumenti > Importa > WordPress
  consultazione.html           pagina locale per leggere/copiare ogni contenuto
  media/<slug>/...             immagini originali raggruppate per articolo
  redirect.csv                 vecchio URL -> nuovo URL (plugin Redirection)
"""
import html
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.parse
from datetime import datetime

OLD_BASE = "https://www.makerstation.it"

# Categorie proposte, assegnate per parole chiave (modificabili dopo l'import)
CATEGORIE = [
    ("fablab-junior", "FabLab Junior", r"junior|ragazzi|bambin"),
    ("corsi-workshop", "Corsi e workshop", r"corso|corsi|workshop|laborator|arduino|raspberr|stampa 3d"),
    ("eventi", "Eventi", r"fiera|maker faire|smau|conferenza|inaugura|open day|notte green|tedx|serata|fab10|illumino"),
    ("progetti", "Progetti", r"progett|time lapse|orion|chitarra|forno|banco prova|pulsantiera|proxmox|materiali di scena"),
]
DEFAULT_CAT = ("vita-del-lab", "Vita del lab")


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80].rstrip("-")


def url_of(rel):
    return OLD_BASE + "/" + urllib.parse.quote(rel)


def cdata(s):
    return "<![CDATA[" + (s or "").replace("]]>", "]]]]><![CDATA[>") + "]]>"


def categorize(p):
    txt = (p["title"] + " " + re.sub(r"<[^>]+>", " ", p["html"])[:600]).lower()
    t = p["title"].lower()
    for slug, name, rx in CATEGORIE:  # priorità al titolo
        if re.search(rx, t):
            return slug, name
    for slug, name, rx in CATEGORIE:
        if re.search(rx, txt):
            return slug, name
    return DEFAULT_CAT


def gallery_block(urls):
    imgs = "\n".join(
        f'<!-- wp:image {{"sizeSlug":"large"}} -->\n<figure class="wp-block-image size-large"><img src="{u}" alt=""/></figure>\n<!-- /wp:image -->'
        for u in urls)
    return ('\n\n<!-- wp:gallery {"linkTo":"media"} -->\n'
            '<figure class="wp-block-gallery has-nested-images columns-default is-cropped">\n'
            f"{imgs}\n</figure>\n<!-- /wp:gallery -->")


def prepare(items, kind, legacy):
    out = []
    for p in items:
        slug = slugify(p["title"]) or slugify(p["slug"])
        imgs = [url_of(i) for i in p["images"]]
        inline = set(re.findall(r'src="([^"]+)"', p["html"]))
        featured = imgs[0] if imgs else None
        gallery = [u for u in imgs[1:] if u not in inline] if kind == "post" else [u for u in imgs if u not in inline]
        content = p["html"]
        if p.get("youtube"):
            content += "".join(f"\n\nhttps://www.youtube.com/watch?v={v}\n" for v in p["youtube"])
        if gallery:
            content += gallery_block(gallery)
        if p["title"] == "Contatti":
            content += "\n\n<p><em>[QUI IL MODULO DI CONTATTO: es. Contact Form 7 o WPForms]</em></p>"
        out.append({**p, "kind": kind, "wp_slug": slug, "featured": featured, "all_images": imgs,
                    "content": content, "cat": categorize(p) if kind == "post" else None})
    return out


def build_wxr(items):
    now = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
    cats = sorted({i["cat"] for i in items if i["cat"]})
    parts = [f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:wfw="http://wellformedweb.org/CommentAPI/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:wp="http://wordpress.org/export/1.2/">
<channel>
<title>Maker Station - FabLab Bassa Romagna</title>
<link>{OLD_BASE}</link>
<description>Migrazione dal vecchio sito</description>
<pubDate>{now}</pubDate>
<language>it-IT</language>
<wp:wxr_version>1.2</wp:wxr_version>
<wp:base_site_url>{OLD_BASE}</wp:base_site_url>
<wp:base_blog_url>{OLD_BASE}</wp:base_blog_url>
<wp:author><wp:author_id>1</wp:author_id><wp:author_login>{cdata('makerstation')}</wp:author_login><wp:author_email>{cdata('info@makerstation.it')}</wp:author_email><wp:author_display_name>{cdata('Maker Station')}</wp:author_display_name></wp:author>
"""]
    for i, (slug, name) in enumerate(cats, 1):
        parts.append(f"<wp:category><wp:term_id>{i}</wp:term_id><wp:category_nicename>{cdata(slug)}</wp:category_nicename><wp:category_parent>{cdata('')}</wp:category_parent><wp:cat_name>{cdata(name)}</wp:cat_name></wp:category>\n")

    att_id = 20000
    for n, it in enumerate(items):
        pid = (1000 + it["legacy_id"]) if it["kind"] == "post" and it["legacy_id"] else 5000 + n
        date = (it["date"] or "2015-01-01") + " 10:00:00"
        thumb_id = None
        atts = []
        for u in it["all_images"]:
            att_id += 1
            if u == it["featured"]:
                thumb_id = att_id
            fname = urllib.parse.unquote(u.rsplit("/", 1)[-1])
            atts.append(f"""<item>
<title>{cdata(os.path.splitext(fname)[0])}</title>
<pubDate>{now}</pubDate><dc:creator>{cdata('makerstation')}</dc:creator>
<content:encoded>{cdata('')}</content:encoded>
<wp:post_id>{att_id}</wp:post_id><wp:post_date>{cdata(date)}</wp:post_date><wp:post_date_gmt>{cdata(date)}</wp:post_date_gmt>
<wp:post_name>{cdata(slugify(os.path.splitext(fname)[0]) + '-' + str(att_id))}</wp:post_name><wp:status>{cdata('inherit')}</wp:status>
<wp:post_parent>{pid}</wp:post_parent><wp:post_type>{cdata('attachment')}</wp:post_type>
<wp:attachment_url>{cdata(u)}</wp:attachment_url>
</item>
""")
        cat = it["cat"]
        meta = f"<wp:postmeta><wp:meta_key>{cdata('_thumbnail_id')}</wp:meta_key><wp:meta_value>{cdata(str(thumb_id))}</wp:meta_value></wp:postmeta>" if thumb_id and it["kind"] == "post" else ""
        meta += f"<wp:postmeta><wp:meta_key>{cdata('_legacy_url')}</wp:meta_key><wp:meta_value>{cdata(it['url'])}</wp:meta_value></wp:postmeta>"
        parts.append(f"""<item>
<title>{cdata(it['title'])}</title>
<pubDate>{now}</pubDate><dc:creator>{cdata('makerstation')}</dc:creator>
<content:encoded>{cdata(it['content'])}</content:encoded>
<excerpt:encoded>{cdata('')}</excerpt:encoded>
<wp:post_id>{pid}</wp:post_id><wp:post_date>{cdata(date)}</wp:post_date><wp:post_date_gmt>{cdata(date)}</wp:post_date_gmt>
<wp:comment_status>{cdata('closed')}</wp:comment_status><wp:ping_status>{cdata('closed')}</wp:ping_status>
<wp:post_name>{cdata(it['wp_slug'])}</wp:post_name><wp:status>{cdata('publish')}</wp:status>
<wp:post_parent>0</wp:post_parent><wp:menu_order>{n if it['kind'] == 'page' else 0}</wp:menu_order>
<wp:post_type>{cdata(it['kind'])}</wp:post_type>
{f'<category domain="category" nicename="{cat[0]}">{cdata(cat[1])}</category>' if cat else ''}
{meta}
</item>
""")
        parts.extend(atts)
    parts.append("</channel>\n</rss>\n")
    return "".join(parts)


def build_html(items, missing):
    rows = []
    for n, it in enumerate(items):
        thumbs = "".join(f'<a href="{u}" target="_blank"><img src="{u}" loading="lazy"></a>' for u in it["all_images"])
        cat = f' · categoria proposta: <b>{it["cat"][1]}</b>' if it["cat"] else ""
        rows.append(f"""<article id="c{n}">
<header><span class="kind">{'Articolo' if it['kind'] == 'post' else 'Pagina'}</span> {it['date'] or ''}{cat}
<h2>{html.escape(it['title'])}</h2>
<div class="btns"><button data-copy="t{n}">Copia titolo</button><button data-copy="h{n}">Copia HTML</button><button data-copy-rich="r{n}">Copia testo formattato</button>
<a href="{it['url']}" target="_blank">vecchia pagina ↗</a> · nuovo slug: <code>{it['wp_slug']}</code> · media: <code>media/{it['wp_slug']}/</code></div></header>
<textarea id="t{n}" hidden>{html.escape(it['title'])}</textarea>
<textarea id="h{n}" hidden>{html.escape(it['html'])}</textarea>
<div class="body" id="r{n}">{it['html']}</div>
<div class="thumbs">{thumbs}</div>
</article>""")
    toc = "".join(f'<li><a href="#c{n}">{html.escape(it["title"])}</a> <small>{it["date"] or "pagina"}</small></li>' for n, it in enumerate(items))
    miss = "".join(f"<li>cartella <code>public/argomenti/{m}</code></li>" for m in missing)
    return f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>Contenuti Maker Station — consultazione</title>
<style>
body{{font:16px/1.55 system-ui,sans-serif;margin:0;display:grid;grid-template-columns:320px 1fr;color:#222}}
nav{{position:sticky;top:0;height:100vh;overflow:auto;background:#f5f5f2;padding:16px;border-right:1px solid #ddd;font-size:14px}}
nav ol{{padding-left:20px}} nav small{{color:#888}}
main{{padding:24px 40px;max-width:900px}}
article{{border-bottom:2px solid #eee;padding:24px 0}}
h2{{margin:.2em 0}} .kind{{background:#222;color:#fff;font-size:12px;padding:2px 6px;border-radius:3px}}
.btns{{font-size:13px;margin:8px 0}} button{{cursor:pointer;margin-right:6px}}
.body img{{max-width:100%;height:auto}} .thumbs img{{height:90px;margin:4px;border-radius:4px}}
.toast{{position:fixed;bottom:20px;right:20px;background:#222;color:#fff;padding:8px 14px;border-radius:4px;display:none}}
</style></head><body>
<nav><b>{sum(1 for i in items if i['kind']=='page')} pagine · {sum(1 for i in items if i['kind']=='post')} articoli</b><ol>{toc}</ol>
<p><b>Non pubblicati sul vecchio sito</b> (solo immagini, testo non disponibile):</p><ul>{miss}</ul></nav>
<main>{''.join(rows)}</main><div class="toast" id="toast">Copiato</div>
<script>
const toast=()=>{{const t=document.getElementById('toast');t.style.display='block';setTimeout(()=>t.style.display='none',1200)}};
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>{{navigator.clipboard.writeText(document.getElementById(b.dataset.copy).value).then(toast)}});
document.querySelectorAll('[data-copy-rich]').forEach(b=>b.onclick=()=>{{const el=document.getElementById(b.dataset.copyRich);
navigator.clipboard.write([new ClipboardItem({{'text/html':new Blob([el.innerHTML],{{type:'text/html'}}),'text/plain':new Blob([el.innerText],{{type:'text/plain'}})}})]).then(toast)}});
</script></body></html>"""


def main(src, legacy, out):
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    os.makedirs(out, exist_ok=True)
    items = prepare(data["pages"], "page", legacy) + prepare(sorted(data["posts"], key=lambda p: p["date"] or "", reverse=True), "post", legacy)

    with open(os.path.join(out, "makerstation-wordpress.xml"), "w", encoding="utf-8") as f:
        f.write(build_wxr(items))

    used = {p["legacy_id"] for p in data["posts"]}
    missing = sorted(int(d) for d in os.listdir(os.path.join(legacy, "public", "argomenti")) if int(d) not in used)
    with open(os.path.join(out, "consultazione.html"), "w", encoding="utf-8") as f:
        f.write(build_html(items, missing))

    with open(os.path.join(out, "redirect.csv"), "w", encoding="utf-8") as f:
        f.write("source,target\n")
        for it in items:
            old = urllib.parse.urlsplit(it["url"]).path
            new = f"/{it['wp_slug']}/"
            f.write(f'"{old}","{new}"\n')

    n = 0
    for it in items:
        for rel in it["images"]:
            srcf = os.path.join(legacy, *rel.split("/"))
            if os.path.exists(srcf):
                d = os.path.join(out, "media", it["wp_slug"])
                os.makedirs(d, exist_ok=True)
                shutil.copy2(srcf, d)
                n += 1
            else:
                print("immagine mancante in locale:", rel)
    print(f"{len(items)} contenuti, {n} immagini copiate, non pubblicati: {missing}")
    for it in items:
        if it["cat"]:
            print(f"  [{it['cat'][1]:17}] {it['title'][:70]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
