"""Pubblica un file Markdown semplice come pagina WordPress (blocchi Gutenberg).

Uso: python -I tools/publish_md.py <file.env> <file.md> [<file.md> ...]

Il file inizia con un frontmatter (title, slug). Se esiste già una pagina con quello
slug (anche in bozza) viene aggiornata e pubblicata, altrimenti viene creata.
Markdown supportato: ## e ### (con {#ancora} opzionale), elenchi "- ", paragrafi,
**grassetto**, *corsivo*, `codice`, [link](url), righe "---" come separatore.
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import wpapi as w  # noqa: E402


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
    return t


def heading(level, text):
    m = re.match(r"(.*?)\s*\{#([\w-]+)\}\s*$", text)
    anchor = m.group(2) if m else None
    text = m.group(1) if m else text
    attrs = {"level": level} if level != 2 else {}
    if anchor:
        attrs["anchor"] = anchor
    a = (" " + str(attrs).replace("'", '"')) if attrs else ""
    idattr = f' id="{anchor}"' if anchor else ""
    return f'<!-- wp:heading{a} -->\n<h{level} class="wp-block-heading"{idattr}>{inline(text)}</h{level}>\n<!-- /wp:heading -->'


def convert(md):
    blocks, para, items = [], [], []

    def flush():
        if para:
            blocks.append("<!-- wp:paragraph -->\n<p>" + "<br>".join(inline(x) for x in para) + "</p>\n<!-- /wp:paragraph -->")
            para.clear()
        if items:
            lis = "".join(f'<!-- wp:list-item -->\n<li>{inline(x)}</li>\n<!-- /wp:list-item -->' for x in items)
            blocks.append(f'<!-- wp:list -->\n<ul class="wp-block-list">{lis}</ul>\n<!-- /wp:list -->')
            items.clear()

    for line in md.splitlines():
        s = line.rstrip()
        if not s.strip():
            flush()
        elif s.startswith("### "):
            flush(); blocks.append(heading(3, s[4:]))
        elif s.startswith("## "):
            flush(); blocks.append(heading(2, s[3:]))
        elif s.strip() == "---":
            flush(); blocks.append('<!-- wp:separator -->\n<hr class="wp-block-separator has-alpha-channel-opacity"/>\n<!-- /wp:separator -->')
        elif s.startswith("- "):
            if para:
                flush()
            items.append(s[2:])
        else:
            if items:
                flush()
            para.append(s.strip())
    flush()
    return "\n\n".join(blocks)


def parse(path):
    txt = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", txt, re.S)
    meta = dict(re.findall(r"^(\w+):\s*(.+)$", m.group(1), re.M))
    return meta, txt[m.end():]


def main(envfile, *files):
    w.load_env(envfile)
    for f in files:
        meta, body = parse(f)
        content = convert(body)
        ex = w.get(f"/wp/v2/pages?slug={meta['slug']}&status=publish,draft,private&context=edit")
        data = {"title": meta["title"], "slug": meta["slug"], "content": content, "status": "publish",
                "comment_status": "closed"}
        r = w.post(f"/wp/v2/pages/{ex[0]['id']}" if ex else "/wp/v2/pages", data)
        print(f"{f} -> #{r['id']} {r['link']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
