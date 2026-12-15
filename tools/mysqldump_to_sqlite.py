"""Converte un dump MySQL (phpMyAdmin) in un database SQLite interrogabile.

Uso: python -I tools/mysqldump_to_sqlite.py <dump.sql> <out.sqlite>
"""
import re
import sqlite3
import sys

ESC = {"0": "\0", "n": "\n", "r": "\r", "t": "\t", "Z": "\x1a", "b": "\b"}


def parse_values(s, i):
    """Parsa la sequenza (..),(..); a partire da s[i]; ritorna (rows, nuovo_indice)."""
    rows = []
    n = len(s)
    while i < n:
        c = s[i]
        if c == "(":
            row, i = parse_tuple(s, i + 1)
            rows.append(row)
        elif c == ";":
            return rows, i + 1
        else:
            i += 1
    return rows, i


def parse_tuple(s, i):
    vals = []
    n = len(s)
    while i < n:
        c = s[i]
        if c == "'":
            buf = []
            i += 1
            while True:
                c = s[i]
                if c == "\\":
                    nx = s[i + 1]
                    buf.append(ESC.get(nx, nx))
                    i += 2
                elif c == "'":
                    if i + 1 < n and s[i + 1] == "'":
                        buf.append("'")
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    buf.append(c)
                    i += 1
            vals.append("".join(buf))
        elif c in ", \n\r\t":
            i += 1
        elif c == ")":
            return vals, i + 1
        else:
            m = re.compile(r"[^,)\s]+").match(s, i)
            tok = m.group(0)
            i = m.end()
            if tok.upper() == "NULL":
                vals.append(None)
            else:
                try:
                    vals.append(int(tok))
                except ValueError:
                    try:
                        vals.append(float(tok))
                    except ValueError:
                        vals.append(tok)
    return vals, i


def main(src, dst):
    with open(src, encoding="utf-8", errors="replace") as f:
        sql = f.read()
    db = sqlite3.connect(dst)
    for m in re.finditer(r"CREATE TABLE `(\w+)` \((.*?)\n\) ENGINE", sql, re.S):
        table = m.group(1)
        cols = re.findall(r"^\s*`(\w+)`", m.group(2), re.M)
        db.execute(f'DROP TABLE IF EXISTS "{table}"')
        db.execute(f'CREATE TABLE "{table}" (' + ", ".join(f'"{c}"' for c in cols) + ")")
    ins = re.compile(r"INSERT INTO `(\w+)` \(([^)]*)\) VALUES")
    for m in ins.finditer(sql):
        table = m.group(1)
        cols = [c.strip(" `") for c in m.group(2).split(",")]
        rows, _ = parse_values(sql, m.end())
        q = f'INSERT INTO "{table}" (' + ",".join(f'"{c}"' for c in cols) + ") VALUES (" + ",".join("?" * len(cols)) + ")"
        db.executemany(q, rows)
    db.commit()
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        print(f"{t}: {db.execute(f'SELECT COUNT(*) FROM \"{t}\"').fetchone()[0]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
