"""Importa i contenuti del vecchio sito direttamente via API REST di WordPress.

Uso: python -I tools/import_rest.py <content.json> <cartella_legacy> <file.env> <file_stato.json>

- carica le immagini originali da legacy/public/... (una sola volta: il file di stato
  ricorda cosa è già stato caricato/creato, quindi lo script si può rilanciare)
- crea categorie, pagine e articoli (data originale, immagine in evidenza, galleria,
  video YouTube come blocco embed, commenti chiusi)
- rimuove form/script del vecchio CMS (la pagina Contatti usa il form WPForms del sito)
- crea i reindirizzamenti 301 nel plugin Redirection usando i permalink reali
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
import wpapi as w  # noqa: E402
from build_export import CATEGORIE, DEFAULT_CAT, prepare  # noqa: E402

WPFORMS_ID = "22"


def save(state, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def clean_html(h):
    h = re.sub(r"<form\b.*?</form>", "", h, flags=re.S | re.I)
    h = re.sub(r"<form\b.*$", "", h, flags=re.S | re.I)  # form non chiuso: taglia fino in fondo
    h = re.sub(r"<script\b.*?</script>", "", h, flags=re.S | re.I)
    h = re.sub(r"</?div[^>]*>", "", h, flags=re.I)
    return h.strip()


def rel_from_url(u):
    path = urllib.parse.unquote(urllib.parse.urlsplit(u).path).lstrip("/")
    return path if path.startswith("public/") else None


def ensure_media(rel, legacy, state, alt):
    if rel in state["media"]:
        return state["media"][rel]
    src = os.path.join(legacy, *rel.split("/"))
    if not os.path.exists(src):
        print("   immagine mancante:", rel)
        return None
    m = w.upload_media(src, fields={"alt_text": alt})
    sizes = (m.get("media_details") or {}).get("sizes") or {}
    info = {"id": m["id"], "full": m["source_url"],
            "large": (sizes.get("large") or sizes.get("full") or {}).get("source_url", m["source_url"])}
    state["media"][rel] = info
    print("   caricata:", rel.rsplit("/", 1)[-1], "->", m["id"])
    return info


def image_block(info):
    return (f'<!-- wp:image {{"id":{info["id"]},"sizeSlug":"large","linkDestination":"media"}} -->\n'
            f'<figure class="wp-block-image size-large"><a href="{info["full"]}"><img src="{info["large"]}" alt="" class="wp-image-{info["id"]}"/></a></figure>\n'
            '<!-- /wp:image -->')


def gallery(infos):
    inner = "\n".join(image_block(i) for i in infos)
    return ('<!-- wp:gallery {"linkTo":"media","sizeSlug":"large"} -->\n'
            '<figure class="wp-block-gallery has-nested-images columns-default is-cropped">\n'
            f"{inner}\n</figure>\n<!-- /wp:gallery -->")


def youtube(v):
    u = f"https://www.youtube.com/watch?v={v}"
    return ('<!-- wp:embed {"url":"' + u + '","type":"video","providerNameSlug":"youtube","responsive":true,"className":"wp-embed-aspect-16-9 wp-has-aspect-ratio"} -->\n'
            '<figure class="wp-block-embed is-type-video is-provider-youtube wp-block-embed-youtube wp-embed-aspect-16-9 wp-has-aspect-ratio"><div class="wp-block-embed__wrapper">\n'
            f"{u}\n</div></figure>\n<!-- /wp:embed -->")


def ensure_categories(state):
    if state.get("cats"):
        return state["cats"]
    cats = {}
    existing = {c["slug"]: c["id"] for c in w.get("/wp/v2/categories?per_page=100")}
    # la categoria predefinita (id 1, "Uncategorized") diventa "Vita del lab"
    r = w.post("/wp/v2/categories/1", {"name": DEFAULT_CAT[1], "slug": DEFAULT_CAT[0]})
    cats[DEFAULT_CAT[0]] = r["id"]
    for slug, name, _ in CATEGORIE:
        cats[slug] = existing.get(slug) or w.post("/wp/v2/categories", {"name": name, "slug": slug})["id"]
    state["cats"] = cats
    return cats


def build_content(it, legacy, state):
    alt = it["title"]
    html = clean_html(it["html"])

    def repl(m):
        rel = rel_from_url(m.group(1))
        info = ensure_media(rel, legacy, state, alt) if rel else None
        return f'src="{info["large"]}"' if info else m.group(0)
    html = re.sub(r'src="([^"]+)"', repl, html)
    inline = set(re.findall(r'src="([^"]+)"', it["html"]))
    infos = []
    for rel in it["images"]:
        info = ensure_media(rel, legacy, state, alt)
        if info:
            infos.append((rel, info))
    featured = infos[0][1]["id"] if (it["kind"] == "post" and infos) else 0
    gal = [i for n, (rel, i) in enumerate(infos)
           if (n > 0 or it["kind"] == "page") and not any(rel in u for u in inline)]
    parts = [html] if html else []  # HTML senza delimitatori = blocco Classico nell'editor
    parts += [youtube(v) for v in it.get("youtube") or []]
    if gal:
        parts.append(gallery(gal))
    if it["title"] == "Contatti":
        parts.append(f'<!-- wp:wpforms/form-selector {{"formId":"{WPFORMS_ID}","displayTitle":false,"displayDesc":false}} /-->')
    return "\n\n".join(parts), featured


def main(src, legacy, envfile, statefile):
    w.load_env(envfile)
    data = json.load(open(src, encoding="utf-8"))
    state = json.load(open(statefile, encoding="utf-8")) if os.path.exists(statefile) else {}
    state.setdefault("media", {})
    state.setdefault("items", {})
    cats = ensure_categories(state)
    save(state, statefile)
    items = prepare(data["pages"], "page", legacy) + prepare(
        sorted(data["posts"], key=lambda p: p["date"] or ""), "post", legacy)
    for n, it in enumerate(items):
        key = it["url"]
        if key in state["items"]:
            continue
        print(f"[{n + 1}/{len(items)}] {it['kind']}: {it['title']}")
        content, featured = build_content(it, legacy, state)
        save(state, statefile)
        body = {"title": it["title"], "slug": it["wp_slug"], "content": content, "status": "publish",
                "comment_status": "closed", "ping_status": "closed"}
        if it["kind"] == "post":
            body.update({"date": (it["date"] or "2015-01-01") + "T10:00:00",
                         "categories": [cats[it["cat"][0]]]})
            if featured:
                body["featured_media"] = featured
        else:
            body["menu_order"] = n
        r = w.post(f"/wp/v2/{it['kind']}s", body)
        state["items"][key] = {"id": r["id"], "kind": it["kind"], "link": r["link"], "title": it["title"]}
        # aggancia le immagini all'articolo/pagina
        for rel in it["images"]:
            if rel in state["media"] and not state["media"][rel].get("attached"):
                w.post(f"/wp/v2/media/{state['media'][rel]['id']}", {"post": r["id"]})
                state["media"][rel]["attached"] = r["id"]
        save(state, statefile)
        print("   ->", r["link"])

    # reindirizzamenti
    state.setdefault("redirects", {})
    for key, v in state["items"].items():
        parts = urllib.parse.urlsplit(key)
        old = parts.path + (("?" + parts.query) if parts.query else "")
        if old in state["redirects"]:
            continue
        target = urllib.parse.urlsplit(v["link"]).path
        r = w.post("/redirection/v1/redirect", {"url": old, "match_type": "url", "action_type": "url",
                                                 "action_code": 301, "action_data": {"url": target},
                                                 "group_id": 1, "regex": False})
        state["redirects"][old] = target
        save(state, statefile)
    print(f"Fatto: {len(state['items'])} contenuti, {len(state['media'])} immagini, {len(state['redirects'])} redirect")


if __name__ == "__main__":
    main(*sys.argv[1:5])
