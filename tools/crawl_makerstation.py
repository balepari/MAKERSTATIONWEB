"""Estrae pagine e articoli dal vecchio sito www.makerstation.it (CMS ASP "GPT").

Uso: python -I tools/crawl_makerstation.py <cartella_output> [<cartella_legacy>]

Produce in <cartella_output>:
  raw/            HTML originale scaricato (cache: rilanciando non riscarica)
  content.json    tutti i contenuti strutturati
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://www.makerstation.it"
UA = "Mozilla/5.0 (site-migration-crawler)"
DELAY = 1.0

MESI = {m: i + 1 for i, m in enumerate(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())}


def fetch(url, rawdir):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", url.replace(BASE, ""))[:150] or "_home"
    path = os.path.join(rawdir, name + ".html")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", errors="replace")
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    time.sleep(DELAY)
    return body


def abs_url(u):
    u = html.unescape(u)
    if u.startswith(("http://", "https://", "mailto:", "javascript:", "#")):
        return u
    return BASE + "/" + u.lstrip("/")


def quote_url(u):
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(urllib.parse.unquote(p.path))))


def original_image(src):
    """public/argomenti/91/foto_b.jpg -> public/argomenti/91/foto.jpg"""
    return re.sub(r"_(a|b|c|d|gpt)(\.\w+)$", r"\2", src)


def parse_date(s):
    m = re.search(r"(\d{1,2})\s+([A-Za-zì]+)\s+(\d{4})", s or "")
    if not m or m.group(2).lower() not in MESI:
        return None
    return f"{m.group(3)}-{MESI[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"


def extract_testo(h):
    i = h.find('<div class="testo">')
    if i < 0:
        return ""
    i += len('<div class="testo">')
    ends = [h.find(x, i) for x in ('<div class="social">', '<div class="destra">')]
    j = min(e for e in ends if e >= 0)
    body = h[i:j].rstrip()
    # rimuove i </div> di chiusura dei contenitori
    while body.endswith("</div>"):
        body = body[: -len("</div>")].rstrip()
        # tieni l'ultimo </div> se nel testo ci sono div aperti non chiusi
        if body.count("<div") > body.count("</div>"):
            body += "</div>"
            break
    return body.strip()


def clean_html(body):
    """Normalizza l'HTML del testo per WordPress."""
    body = re.sub(r'src="(?!https?:)([^"]+)"', lambda m: f'src="{quote_url(abs_url(original_image(m.group(1))))}"', body)
    body = re.sub(r'href="(?!https?:|mailto:|javascript:|#)([^"]+)"', lambda m: f'href="{abs_url(m.group(1))}"', body)
    body = re.sub(r"<p>\s*(&nbsp;| )?\s*</p>", "", body)
    body = re.sub(r"\n\s+", "\n", body)
    return body.strip()


def parse_detail(h, url):
    if 'class="totalePost"' in h:
        raise ValueError("link morto: il server ha restituito l'elenco articoli")
    start = h.find('<div class="dettaglioArgomento">')
    if start < 0:
        start = h.find('<div class="sinistra">')
    det = h[start:h.find('<div class="destra">', start)]
    title = re.search(r"<h3><span>(.*?)</span></h3>", det, re.S)
    data = re.search(r'<p class="data">(.*?)</p>', det)
    gal_id = re.search(r'id="galleria(\d+)"', det)
    imgs, seen = [], set()
    gal = re.search(r'class="gpt_gal_galleria">(.*?)<div class="gpt_gal_anteprime"', det, re.S)
    captions = re.findall(r'class="gpt_gal_didascalia"[^>]*>(.*?)</div>', gal.group(1)) if gal else []
    for src in re.findall(r'src="(public/[^"]+)"', det):
        o = original_image(html.unescape(src))
        if o not in seen:
            seen.add(o)
            imgs.append(o)
    youtube = sorted(set(re.findall(r"(?:youtube\.com/(?:watch\?v=|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})", h)))
    raw = extract_testo(h)
    return {
        "url": url,
        "slug": urllib.parse.unquote(url.rstrip("/").rsplit("/", 1)[-1]),
        "title": html.unescape(title.group(1).strip()) if title else "",
        "date_text": data.group(1) if data else None,
        "date": parse_date(data.group(1)) if data else None,
        "legacy_id": int(gal_id.group(1)) if gal_id else None,
        "gallery_captions": [html.unescape(c) for c in captions],
        "images": imgs,
        "youtube": youtube,
        "html": clean_html(raw),
    }


def local_gallery(legacy_dir, kind, legacy_id):
    """Elenca le immagini originali (senza suffissi _a/_b/...) dalla copia locale del vecchio sito."""
    folder = "argomenti" if kind == "posts" else "pagine"
    d = os.path.join(legacy_dir, "public", folder, str(legacy_id))
    if not os.path.isdir(d):
        return []
    files = sorted(f for f in os.listdir(d)
                   if re.search(r"\.(jpe?g|png|gif)$", f, re.I) and not re.search(r"_(a|b|c|d|gpt)\.\w+$", f))
    return [f"public/{folder}/{legacy_id}/{f}" for f in files]


def main(out, legacy_dir=None):
    rawdir = os.path.join(out, "raw")
    os.makedirs(rawdir, exist_ok=True)
    home = fetch(BASE + "/", rawdir)

    # pagine statiche dal menu
    pages = [BASE + "/ita/Chi-siamo"]
    for href in dict.fromkeys(re.findall(r'class="backHome" href="([^"]+)"', fetch(BASE + "/ita/Chi-siamo", rawdir))):
        if href.endswith("/Home"):
            continue
        pages.append(href)

    # articoli: lista paginata
    posts = list(dict.fromkeys(re.findall(r'href="(https://www\.makerstation\.it/ita/Blog/[^"]+)"', home)))
    n = 2
    while True:
        h = fetch(f"{BASE}/index.asp?pris_argomenti={n}", rawdir)
        new = [u for u in dict.fromkeys(re.findall(r'href="(https://www\.makerstation\.it/ita/Blog/[^"]+)"', h)) if u not in posts]
        print(f"lista pag {n}: {len(new)} nuovi")
        if not new:
            break
        posts += new
        n += 1

    # mappa URL -> ID articolo dagli elenchi (serve per gli URL rotti, es. titoli con ":")
    url_id = {}
    for f in os.listdir(rawdir):
        with open(os.path.join(rawdir, f), encoding="utf-8") as fh:
            for m in re.finditer(r'<a href="(https://www\.makerstation\.it/ita/Blog/[^"]+)"[^>]*><img id="imgArg(\d+)"', fh.read()):
                url_id[m.group(1)] = int(m.group(2))

    result = {"pages": [], "posts": []}
    for kind, urls in (("pages", pages), ("posts", posts)):
        for u in urls:
            try:
                d = parse_detail(fetch(u, rawdir), u)
            except ValueError as e:
                if u not in url_id:
                    print("SALTATO", u, "-", e)
                    continue
                alt = f"{BASE}/index.asp?lan=ita&pag=Blog/{url_id[u]}"
                print("URL rotto, recupero per ID:", alt)
                d = parse_detail(fetch(alt, rawdir), u)
            if legacy_dir and d["legacy_id"]:
                d["images"] = local_gallery(legacy_dir, kind, d["legacy_id"]) or d["images"]
            result[kind].append(d)
            print(kind, d["date"], d["legacy_id"], d["title"][:60], f"img={len(d['images'])} yt={len(d['youtube'])}")

    result["posts"].sort(key=lambda p: p["date"] or "")
    with open(os.path.join(out, "content.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"\nTotale: {len(result['pages'])} pagine, {len(result['posts'])} articoli")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
