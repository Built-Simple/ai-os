"""In-process fake HubSpot and Airtable servers for tests. No real network."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

TOKEN = "fake-token-123"
PAGE = 2  # tiny pages so paging code is exercised


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, handler):
        super().__init__(("127.0.0.1", 0), handler)
        self.log = []            # (method, path, body)
        self.clock = "2026-01-01T00:00:00Z"
        self.fail_429 = 0
        self.seq = 0
        self.thread = threading.Thread(target=lambda: self.serve_forever(0.02), daemon=True)
        self.thread.start()

    @property
    def url(self):
        return "http://127.0.0.1:%d" % self.server_address[1]

    def stop(self):
        self.shutdown()
        self.server_close()


class _H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, obj, headers=None):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def handle_any(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n)) if n else None
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        self.server.log.append((self.command, u.path, body))
        if self.headers.get("Authorization") != "Bearer " + TOKEN:
            return self.reply(401, {"message": "bad token"})
        if self.server.fail_429 > 0:
            self.server.fail_429 -= 1
            return self.reply(429, {"message": "slow down"}, {"Retry-After": "0"})
        self.route(self.command, unquote(u.path), q, body)

    do_GET = do_POST = do_PATCH = handle_any


def _bind(srv):
    def route(handler, method, path, q, body):
        srv._route(handler, method, path, q, body)
    return type("H", (_H,), {"route": route})


class FakeHubSpot(_Server):
    def __init__(self):
        self.objs = {}   # type -> {id: {"properties":..., "updatedAt":...}}
        super().__init__(_bind(self))

    def _route(self, h, method, path, q, body):
        parts = path.strip("/").split("/")          # crm v3 objects <type> [id|search]
        t = parts[3]
        store = self.objs.setdefault(t, {})
        if method == "GET" and len(parts) == 4:
            ids = sorted(store, key=int)
            start = int(q.get("after", 0))
            page = ids[start:start + PAGE]
            res = {"results": [dict(id=i, **store[i]) for i in page]}
            if start + PAGE < len(ids):
                res["paging"] = {"next": {"after": str(start + PAGE)}}
            return h.reply(200, res)
        if method == "POST" and parts[-1] == "search":
            f = body["filterGroups"][0]["filters"][0]
            hits = [dict(id=i, **o) for i, o in store.items()
                    if str(o["properties"].get(f["propertyName"], "")) == str(f["value"])]
            return h.reply(200, {"results": hits})
        if method == "POST":
            self.seq += 1
            i = str(self.seq)
            store[i] = {"properties": dict(body["properties"]), "updatedAt": self.clock}
            if "associations" in body:
                store[i]["associations"] = body["associations"]
            return h.reply(201, dict(id=i, **store[i]))
        if method == "PATCH":
            i = parts[4]
            if i not in store:
                return h.reply(404, {"message": "nope"})
            store[i]["properties"].update(body["properties"])
            store[i]["updatedAt"] = self.clock
            return h.reply(200, dict(id=i, **store[i]))
        h.reply(404, {})


class FakeAirtable(_Server):
    def __init__(self, base="appFAKE"):
        self.base = base
        self.tables = {}  # name -> {id: {"fields":...}}
        super().__init__(_bind(self))

    def _route(self, h, method, path, q, body):
        parts = path.strip("/").split("/")          # v0 <base> <table> [id]
        if parts[1] != self.base:
            return h.reply(404, {})
        store = self.tables.setdefault(parts[2], {})
        if method == "GET":
            ids = sorted(store)
            if "filterByFormula" in q:
                m = re.fullmatch(r"LOWER\(\{(\w+)\}\)='(.*)'", q["filterByFormula"])
                want = m.group(2).replace("\\'", "'").replace("\\\\", "\\")
                ids = [i for i in ids
                       if str(store[i]["fields"].get(m.group(1), "")).lower() == want]
                return h.reply(200, {"records": [dict(id=i, **store[i]) for i in ids]})
            start = int(q.get("offset", 0))
            res = {"records": [dict(id=i, **store[i]) for i in ids[start:start + PAGE]]}
            if start + PAGE < len(ids):
                res["offset"] = str(start + PAGE)
            return h.reply(200, res)
        if method == "POST":
            self.seq += 1
            i = "rec%05d" % self.seq
            store[i] = {"fields": dict(body["fields"])}
            return h.reply(200, dict(id=i, **store[i]))
        if method == "PATCH":
            i = parts[3]
            if i not in store:
                return h.reply(404, {})
            store[i]["fields"].update(body["fields"])
            return h.reply(200, dict(id=i, **store[i]))
        h.reply(404, {})
