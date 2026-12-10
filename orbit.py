"""Self-hosted RSS Orbit. Python 3.11+ and curl."""
import concurrent.futures
import datetime as dt
import email.utils
import hashlib
import ipaddress
import json
import os
import socket
import sqlite3
import subprocess
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ORBIT_DATA", ROOT / "data"))
CONFIG = Path(os.environ.get("ORBIT_CONFIG", ROOT / "sources.json"))
LIMIT = 2_000_000

class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def plain(raw):
    parser = PlainText()
    parser.feed(raw)
    return " ".join(" ".join(parser.parts).split())

def link(raw):
    try:
        url = urlsplit(raw)
        if url.scheme in ("https", "http") and url.hostname and not url.username and not url.password:
            return urlunsplit((url.scheme, url.netloc.lower(), url.path or "/", url.query, ""))
    except ValueError:
        pass
    return ""

def timestamp(raw):
    try:
        try:
            date = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            date = email.utils.parsedate_to_datetime(raw)
        if date.tzinfo:
            return date.astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        pass
    return None

def parse(data, base):
    if len(data) > LIMIT or b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper() or b'\0' in data:
        raise ValueError("unsupported XML")
    root = ET.fromstring(data)
    for element in root.iter():
        element.tag = element.tag.split("}")[-1]
    if root.tag not in ("rss", "RDF", "feed"):
        raise ValueError("unsupported feed")
    result = {}
    for item in (root.findall("entry") if root.tag == "feed" else root.findall(".//item"))[:200]:
        def field(*names):
            for name in names:
                node = item.find(name)
                if node is not None:
                    return "".join(node.itertext()).strip()
            return ""
        target = field("link") or next((a.get("href","") for a in item.findall("link") if a.get("rel","alternate") == "alternate"), "")
        target = link(urljoin(base, target)) if target else ""
        title = plain(field("title"))[:350]
        key = field("id", "guid") or target
        if not key or not title:
            continue
        stable = hashlib.sha256(key.encode()).hexdigest()[:32]
        result[stable] = dict(id=stable, title=title, url=target, summary=plain(field("description","summary","content","encoded"))[:1200], published=timestamp(field("published","pubDate","date","updated")))
    return list(result.values())

def fetch(url):
    deadline = time.monotonic() + 30
    original_host = urlsplit(url).hostname
    trusted_proxy = os.environ.get("ORBIT_TRUSTED_PROXY")
    for _ in range(4):
        dest = urlsplit(url)
        if dest.scheme != "https" or not dest.hostname or dest.username or dest.password or dest.port not in (None,443):
            raise ValueError("invalid destination")
        if trusted_proxy:
            if dest.hostname != original_host:
                raise ValueError("cross-origin proxy redirect")
            # Administrator-provided proxy must reject non-public IPs at connect time.
            transport = ["--proxy",trusted_proxy,"--noproxy",""]
        else:
            ips = [ipaddress.ip_address(r[4][0]) for r in socket.getaddrinfo(dest.hostname,443,type=socket.SOCK_STREAM)]
            if not ips or any(not ip.is_global or ip.is_multicast or getattr(ip,"ipv4_mapped",None) for ip in ips):
                raise ValueError("invalid destination")
            address = str(ips[0]) if ips[0].version == 4 else f"[{ips[0]}]"
            transport = ["--noproxy","*","--resolve",f"{dest.hostname}:443:{address}"]
        with tempfile.NamedTemporaryFile() as body:
            remaining = max(.1, deadline-time.monotonic())
            response = subprocess.run(["curl","-q","--silent",*transport,"--proto","=https","--connect-timeout","10","--max-time",str(remaining),"--max-filesize",str(LIMIT),"-A","RSS-Orbit/1.0","-o",body.name,"-w","%{http_code}\n%{redirect_url}","--",url],capture_output=True,timeout=remaining+1,check=True)
            code, redirect = response.stdout.decode().split("\n",1)
            if code in ("301","302","303","307","308") and redirect:
                url = redirect
                continue
            if code != "200":
                raise ValueError("HTTP "+code)
            return parse(body.read(LIMIT+1),url)
    raise ValueError("redirect limit")

class Store:
    def __init__(self, sources, path):
        self.sources = [s for s in sources if s["enabled"]]
        if len({s["id"] for s in self.sources}) != len(self.sources):
            raise ValueError("duplicate source id")
        self.path = path
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS feeds(id TEXT PRIMARY KEY,version INTEGER,attempt REAL,success REAL,failures INTEGER,items TEXT)")
            if "error" not in {r[1] for r in db.execute("PRAGMA table_info(feeds)")}:
                db.execute("ALTER TABLE feeds ADD COLUMN error TEXT")
        self.lock = threading.Lock()
        self.pending = set()
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=4)

    def db(self):
        return sqlite3.connect(self.path,timeout=15)

    def schedule(self, force=False):
        now = time.time()
        with self.lock, self.db() as db:
            for src in self.sources:
                key = src["id"]
                row = db.execute("SELECT attempt,failures FROM feeds WHERE id=?",(key,)).fetchone()
                interval = max(30,min(86400,src["interval"]))
                wait = min(3600,30*2**min(row[1],7)) if row and row[1] else (30 if force else interval)
                if key in self.pending or (row and now-row[0] < wait):
                    continue
                db.execute("INSERT OR IGNORE INTO feeds(id,version,attempt,success,failures,items) VALUES(?,0,0,NULL,0,'[]')",(key,))
                version = db.execute("UPDATE feeds SET version=version+1, attempt=? WHERE id=? RETURNING version",(now,key)).fetchone()[0]
                db.commit()
                self.pending.add(key)
                self.pool.submit(self.refresh,src,version)

    def refresh(self,src,version):
        key = src["id"]
        try:
            fresh = fetch(src["url"])
            now = time.time()
            with self.db() as db:
                old = json.loads(db.execute("SELECT items FROM feeds WHERE id=?",(key,)).fetchone()[0])
                merged = {i["id"]:i for i in fresh}
                for item in old:
                    merged.setdefault(item["id"],item)
                items = sorted(merged.values(),key=lambda i:i["published"] or "",reverse=True)[:100]
                db.execute("UPDATE feeds SET success=?,failures=0,error=NULL,items=? WHERE id=? AND version=?",(now,json.dumps(items),key,version))
        except Exception as exc:
            if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)) or getattr(exc,"returncode",0)==28:
                reason = "连接超时"
            elif isinstance(exc,ValueError) and str(exc).startswith("HTTP ") and str(exc)[5:].isdigit():
                reason = str(exc)
            elif isinstance(exc,(ET.ParseError,ValueError)):
                reason = "响应或地址无效"
            else:
                reason = "读取失败"
            with self.db() as db:
                db.execute("UPDATE feeds SET failures=failures+1,error=? WHERE id=? AND version=?",(reason,key,version))
        finally:
            with self.lock:
                self.pending.discard(key)

    def snapshot(self):
        with self.db() as db:
            rows = {r[0]:r[1:] for r in db.execute("SELECT id,attempt,success,failures,items,error FROM feeds")}
        sources=[]
        items=[]
        for s in self.sources:
            attempt,success,failures,raw,error = rows.get(s["id"],(None,None,0,"[]",None))
            sources.append(dict(id=s["id"],name=s["name"],category=s["category"],attempt=attempt,success=success,stale=bool(failures),error=error))
            items.extend(dict(i,source=s["id"]) for i in json.loads(raw))
        return dict(demo=False,asOf=time.time(),sources=sources,items=items)

def serve():
    DATA.mkdir(parents=True,exist_ok=True)
    store = Store(json.loads(CONFIG.read_text()),DATA/"orbit.sqlite")
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,directory=str(ROOT/"web"),**kwargs)
        def do_GET(self):
            if self.path != "/api/feed":
                return super().do_GET()
            body = json.dumps(store.snapshot()).encode()
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(body)
        def do_POST(self):
            if self.path != "/api/refresh" or self.headers.get("X-Orbit-Refresh") != "1":
                return self.send_error(403)
            store.schedule(force=True)
            self.send_response(202)
            self.end_headers()
    def schedule():
        while True:
            store.schedule()
            time.sleep(15)
    threading.Thread(target=schedule,daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT",8080))),Handler).serve_forever()

if __name__ == "__main__":
    serve()
