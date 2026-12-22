"""Helper minimale per l'API REST di WordPress (credenziali da file .env: WP_USER, WP_APP_PASSWORD)."""
import os, json, base64, urllib.request, urllib.error, mimetypes, uuid

BASE = os.environ.get("WP_BASE", "https://www.makerstation.it/wp-json")

def load_env(path):
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))

def _auth():
    tok = base64.b64encode(f"{os.environ['WP_USER']}:{os.environ['WP_APP_PASSWORD']}".encode()).decode()
    return {"Authorization": "Basic " + tok, "User-Agent": "makerstation-migrazione"}

def call(method, path, data=None, raw=None, headers=None, base=BASE):
    h = _auth()
    body = None
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    req = urllib.request.Request(base + path, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            txt = r.read().decode("utf-8")
            return json.loads(txt) if txt else None
    except urllib.error.HTTPError as e:
        msg = e.read()[:500].decode("utf-8", "replace")
        raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {msg}") from None

def get(path): return call("GET", path)
def post(path, data): return call("POST", path, data)
def delete(path): return call("DELETE", path)

def upload_media(filepath, filename=None, fields=None):
    filename = filename or os.path.basename(filepath)
    ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    data = open(filepath, "rb").read()
    m = call("POST", "/wp/v2/media", raw=data, headers={
        "Content-Type": ctype,
        "Content-Disposition": f'attachment; filename="{filename}"'})
    if fields:
        m = post(f"/wp/v2/media/{m['id']}", fields)
    return m

def multipart(path, fields, files):
    """fields: dict str->str; files: dict name->(filename, bytes, ctype)"""
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (fn, content, ct) in files.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + content + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return call("POST", path, raw=b"".join(parts), headers={"Content-Type": f"multipart/form-data; boundary={b}"})
