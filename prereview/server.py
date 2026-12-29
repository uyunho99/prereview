"""화면과 작업 폴더를 잇는 로컬 서버. 내 컴퓨터(127.0.0.1)에서만 열린다."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .store import ROOT, Problem

WEB = ROOT / "web"
FILES = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
         "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
ACTIONS = {
    "approve": lambda ws, b: ws.approve(b["draft"]),
    "decide": lambda ws, b: ws.decide(b["draft"], b["item"], b.get("action"), b.get("text")),
    "sample-meeting": lambda ws, b: ws.load_sample_meeting(b["draft"]),
    "outcome": lambda ws, b: ws.outcome(b["draft"], b["item"], b["hit"]),
    "add-criterion": lambda ws, b: ws.add_criterion(b["draft"], b["missed"]),
    "confirm-criterion": lambda ws, b: ws.confirm_criterion(b["criterion"], b["scope"]),
    "reject-criterion": lambda ws, b: ws.reject_criterion(b["criterion"]),
}


def data_js(state):
    text = json.dumps(state, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return "window.PREREVIEW = " + text + ";\n"


def make_server(ws, port=8765):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, code, body, kind="application/json"):
            body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.end_headers()
            self.wfile.write(body)

        def error(self, code, text):
            self.reply(code, json.dumps({"error": text}, ensure_ascii=False))

        def hosts(self):
            p = self.server.server_address[1]
            return (f"127.0.0.1:{p}", f"localhost:{p}")

        def trusted(self):
            """다른 웹사이트가 이 서버를 몰래 부르거나 초안을 읽어 가지 못하게 한다."""
            if self.headers.get("Sec-Fetch-Site", "none") not in ("same-origin", "none"):
                return False
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in self.hosts() and \
                (origin is None or origin in ["http://" + h for h in self.hosts()])

        def do_GET(self):
            if not self.trusted():
                return self.error(403, "허용하지 않는 접근입니다.")
            path = self.path.split("?")[0]
            try:
                if path in FILES:
                    name, kind = FILES[path]
                    return self.reply(200, (WEB / name).read_text(encoding="utf-8"), kind)
                with lock:
                    if path == "/data.js":
                        return self.reply(200, data_js(ws.state("local")), "text/javascript")
                    if path == "/api/state":
                        return self.reply(200, json.dumps(ws.state("local"), ensure_ascii=False))
            except Problem as e:
                return self.error(500, str(e))
            self.error(404, "없는 주소입니다.")

        def do_POST(self):
            if not self.trusted():
                return self.error(403, "허용하지 않는 접근입니다.")
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.error(415, "JSON만 받습니다.")
            name = self.path[5:] if self.path.startswith("/api/") else ""
            if name not in ACTIONS:
                return self.error(404, "없는 주소입니다.")
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 20000:
                    return self.error(413, "요청 크기가 맞지 않습니다.")
                body = json.loads(self.rfile.read(size))
                with lock:
                    ACTIONS[name](ws, body)
                    state = ws.state("local")
                self.reply(200, json.dumps(state, ensure_ascii=False))
            except Problem as e:
                self.error(400, str(e))
            except (KeyError, TypeError, AttributeError, ValueError):
                self.error(400, "요청 형식이 맞지 않습니다.")

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
