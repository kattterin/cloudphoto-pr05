import ipaddress
import os
import socket
from urllib.parse import urlsplit
import urllib3
from flask import Flask, request, abort
from werkzeug.exceptions import HTTPException
from storage import Albums

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 65536


def store():
    return Albums(base=os.environ["PUBLIC_BASE"].rstrip("/"))


def fields(*names):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or any(not isinstance(data.get(k), str) or not data[k] for k in names):
        abort(400)
    return [data[k] for k in names]


def download(url):
    try:
        parsed = urlsplit(url)
        secure = parsed.scheme == "https"
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
            abort(400)
        port = 443 if secure else 80
        if parsed.port not in (None, port) or any(c.isspace() for c in url):
            abort(400)
        host = parsed.hostname.encode("idna").decode()
        ip = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
        address = ipaddress.ip_address(ip)
        if not address.is_global or address.is_multicast:
            abort(400)
        pool = (urllib3.HTTPSConnectionPool(ip, port, server_hostname=host, assert_hostname=host)
                if secure else urllib3.HTTPConnectionPool(ip, port))
        path = (parsed.path or "/") + ("?" + parsed.query if parsed.query else "")
        with pool, pool.urlopen("GET", path, headers={"Host": host}, timeout=10,
                                retries=False, redirect=False, preload_content=False) as res:
            if res.status != 200:
                abort(502)
            if res.headers.get("Content-Type", "").split(";")[0].lower() != "image/jpeg":
                abort(415)
            data = res.read(10485761, decode_content=False)
            if len(data) > 10485760 or not data.startswith(b"\xff\xd8"):
                abort(415)
            return data
    except (ValueError, UnicodeError):
        abort(400)
    except (OSError, urllib3.exceptions.HTTPError):
        abort(502)


@app.errorhandler(Exception)
def error(exc):
    status = 404 if isinstance(exc, FileNotFoundError) else exc.code if isinstance(exc, HTTPException) else 500
    code = {400:"BAD_REQUEST", 404:"NOT_FOUND", 415:"UNSUPPORTED_MEDIA_TYPE",
            502:"BAD_GATEWAY"}.get(status, "INTERNAL_ERROR")
    return {"error": {"code": code, "message": code.replace("_", " ").capitalize()}}, status


@app.post("/albums")
def create():
    name, = fields("name")
    return store().create(name), 201


@app.get("/")
@app.get("/albums")
@app.get("/albums/")
def index():
    return {"albums": store().items()}

@app.get("/albums/<aid>/photos")
def photos(aid):
    db = store()
    return {"id": aid, "name": db.album(aid), "photos": db.items(aid)}


@app.post("/albums/<aid>/photos")
def upload(aid):
    db = store()
    db.album(aid)
    name, url = fields("photo", "url")
    return db.upload(aid, name, download(url)), 201


@app.delete("/albums/<aid>")
@app.delete("/albums/<aid>/photos/<pid>")
def delete(aid, pid=None):
    store().delete(aid, pid)
    return "", 204
