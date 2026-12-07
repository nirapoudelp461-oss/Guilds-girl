#!/usr/bin/env python3
"""Read-only TZR dashboard server; supports Render and optional HTTP Basic Auth."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, urllib.parse, os, sys, base64, hmac

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "TZR"
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "10000"))
DASH_USER = os.environ.get("TZR_DASH_USER", "admin")
DASH_PASSWORD = os.environ.get("TZR_DASH_PASSWORD", "")

def read_json(name, default):
    p = DATA_DIR / name
    try:
        with p.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return default

def load_data():
    accounts = read_json("accounts.json", [])
    if not isinstance(accounts, list):
        accounts = []
    safe_accounts = []
    for a in accounts:
        if not isinstance(a, dict):
            continue
        safe_accounts.append({
            k: a.get(k) for k in
            ("uid", "account_id", "nickname", "name", "region", "level", "exp", "status")
            if k in a
        })
    teams = []
    team_dir = DATA_DIR / "teams"
    if team_dir.is_dir():
        for p in sorted(team_dir.glob("*.json")):
            try:
                with p.open("r", encoding="utf-8") as f:
                    item = json.load(f)
                if isinstance(item, dict):
                    # Team records are displayed as dashboard data; never return
                    # arbitrary nested fields that could contain credentials.
                    teams.append({
                        k: item.get(k) for k in
                        ("name", "team_name", "clan_name", "uid", "member_count",
                         "members", "level", "total_glory", "weekly_glory", "status")
                        if k in item
                    })
            except (OSError, ValueError, TypeError):
                pass
    history = read_json("clan_history.json", {})
    glory = read_json("glory.json", {})
    files = [{"name": n, "exists": (DATA_DIR/n).is_file() or (DATA_DIR/n).is_dir()}
             for n in ("accounts.json", "clan_history.json", "clan_state.json",
                       "glory.json", "devices.json", "teams")]
    # No device fingerprints, IP addresses, tokens, passwords, or bot source
    # are served to the browser.
    return {
        "accounts": safe_accounts,
        "teams": teams,
        "history": history if isinstance(history, dict) else {},
        "glory": glory if isinstance(glory, dict) else {},
        "files": files
    }

class Handler(BaseHTTPRequestHandler):
    def authorized(self):
        # Require a password on hosted deployments. Render must set this env var.
        if not DASH_PASSWORD:
            return False
        header = self.headers.get("Authorization", "")
        if not header.startswith("Basic "):
            return False
        try:
            decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
            username, password = decoded.split(":", 1)
        except Exception:
            return False
        return (hmac.compare_digest(username, DASH_USER) and
                hmac.compare_digest(password, DASH_PASSWORD))

    def require_auth(self):
        if self.authorized():
            return True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="TZR Dashboard", charset="UTF-8"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if not self.require_auth():
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            body = (ROOT / "dashboard.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/local-data":
            body = json.dumps(load_data(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, fmt, *args):
        # Avoid logging request headers or sensitive content.
        print("[dashboard] " + fmt % args)

if __name__ == "__main__":
    if not DATA_DIR.is_dir():
        print("Missing TZR data folder next to dashboard_server.py")
        sys.exit(1)
    if not DASH_PASSWORD:
        print("Set TZR_DASH_PASSWORD in the environment before starting.")
        sys.exit(1)
    print(f"TZR hosted dashboard listening on 0.0.0.0:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
