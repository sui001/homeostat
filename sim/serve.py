"""Serve Der Volkshomöostat on this laptop, with the pot nodes and the TL fader on USB. No arm needed.

    python sim/serve.py          then open http://localhost:8792/sim
    SIM_PORT=8800 python sim/serve.py

The page also opens straight from GitHub Pages or as a file, but then it runs on its own: only a page served from here
(or from the Kinova layout editor, which serves the same page at /sim) can reach the nodes and the fader.

Routes: /sim (the page), /fader (the fader's own page), /api/node, /api/fader, /api/version. Same as the editor's.
"""
import json, os, subprocess, sys
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fader, node

PORT = int(os.environ.get("SIM_PORT", 8792))


def version():
    """Short commit, its date, and how many files under sim/ differ from it (the Kinova editor reads VERSION instead)."""
    git = lambda *a: subprocess.run(["git"] + list(a), cwd=HERE, capture_output=True, text=True, timeout=5).stdout.strip()
    try:
        c = git("rev-parse", "--short", "HEAD")
        if c:
            v = dict(commit=c, date=git("log", "-1", "--format=%cI"), changes=len(git("status", "--porcelain", ".").splitlines()))
            d = datetime.fromisoformat(v["date"]).strftime("%d %b %H:%M")
            v["label"] = c + " · " + d + (" +%d uncommitted" % v["changes"] if v["changes"] else "")
            return v
    except Exception:
        pass
    return dict(commit="unknown", label="unknown")


VERSION = version()
PAGES = {"/": "volkshomeostat.html", "/sim": "volkshomeostat.html", "/sim/": "volkshomeostat.html",
         "/volkshomeostat.html": "volkshomeostat.html", "/homeostat.html": "volkshomeostat.html",
         "/fader": "fader.html", "/fader/": "fader.html"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/":                 # the page checks its own path ends in /sim before it talks to the nodes
                self.send_response(302); self.send_header("Location", "/sim"); self.end_headers(); return
            if u.path in PAGES:
                return self.send(200, open(os.path.join(HERE, PAGES[u.path]), "rb").read(), "text/html; charset=utf-8")
            if u.path == "/api/fader":       # ?tl=<deg>&id=<page>[&claim=1]: where that page's TL is now
                s = dict(driving=None)
                if "id" in q:
                    tl = q.get("tl")
                    s["driving"] = fader.follow(float(tl) if tl not in (None, "") else None, q["id"], q.get("claim") == "1")
                return self.send(200, dict(fader.state(), **s))
            if u.path == "/api/node":        # ?id=<page>[&claim=1][&n=t,a,b,c][&cmd=...]
                s = dict(driving=None)
                if "id" in q:
                    n = q.get("n")
                    s["driving"] = node.send(q["id"], q.get("claim") == "1", n.split(",") if n else None, q.get("cmd"))
                return self.send(200, dict(node.state(), **s))
            if u.path == "/api/version":
                return self.send(200, VERSION)
            return self.send(404, dict(error="not found"))
        except Exception as e:
            return self.send(500, dict(error=str(e)))


if __name__ == "__main__":
    print("homeostat sim %s on http://localhost:%d/sim  (Ctrl-C to stop)" % (VERSION["label"], PORT), flush=True)
    fader.start()
    node.start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
