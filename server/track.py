#!/usr/bin/env python3
"""
student.omapps.in — visitor tracker.

A tiny stdlib HTTP service (no deps) that sits behind nginx at /track.
On each real visit it geolocates the client IP and emails admin@omapps.in.

Behavior:
  - skips obvious bots/crawlers (User-Agent filter)
  - dedupes: at most one email per unique IP per day
  - geo-lookup via ip-api.com (free, no key)
  - email via Hostinger SMTP (SSL) using creds from EnvironmentFile

Config comes from environment (see /etc/student-track.env). Listens on
127.0.0.1:$PORT; nginx forwards the real client IP via X-Forwarded-For.
"""
import json
import os
import re
import smtplib
import ssl
import threading
import urllib.parse
import urllib.request
from datetime import date
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CFG = {
    "SMTP_HOST": os.environ.get("SMTP_HOST", "smtp.hostinger.com"),
    "SMTP_PORT": int(os.environ.get("SMTP_PORT", "465")),
    "SMTP_USER": os.environ.get("SMTP_USER", ""),
    "SMTP_PASS": os.environ.get("SMTP_PASS", ""),
    "MAIL_TO":   os.environ.get("MAIL_TO", "admin@omapps.in"),
    "MAIL_FROM": os.environ.get("MAIL_FROM") or os.environ.get("SMTP_USER", ""),
    "SITE":      os.environ.get("SITE", "student.omapps.in"),
}
LISTEN = ("127.0.0.1", int(os.environ.get("PORT", "4005")))
SEEN_FILE = os.environ.get("SEEN_FILE", "/opt/student-track/seen.json")

BOT_RE = re.compile(
    r"(bot|crawl|spider|slurp|bingpreview|facebookexternal|embedly|quora|"
    r"pinterest|vkshare|whatsapp|telegram|preview|monitor|uptime|pingdom|"
    r"curl|wget|python-requests|httpclient|headless|lighthouse|ahrefs|"
    r"semrush|mj12|dotbot|petalbot|gptbot|ccbot|claudebot|amazonbot|bytespider)",
    re.I,
)

_lock = threading.Lock()


def _load_seen():
    try:
        with open(SEEN_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def _save_seen(d):
    try:
        tmp = SEEN_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, SEEN_FILE)
    except Exception as e:
        print("SEEN WRITE ERROR:", e, flush=True)


def _geo(ip):
    fields = ("status,message,country,regionName,city,zip,isp,org,as,"
              "lat,lon,timezone,query,mobile,proxy,hosting")
    url = "http://ip-api.com/json/%s?fields=%s" % (urllib.parse.quote(ip), fields)
    try:
        with urllib.request.urlopen(url, timeout=6) as r:
            return json.load(r)
    except Exception as e:
        return {"status": "fail", "message": str(e)}


def _send_mail(subject, body):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = CFG["MAIL_FROM"]
    msg["To"] = CFG["MAIL_TO"]
    msg.set_content(body)
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(CFG["SMTP_HOST"], CFG["SMTP_PORT"], context=ctx, timeout=20) as s:
        s.login(CFG["SMTP_USER"], CFG["SMTP_PASS"])
        s.send_message(msg)


def _handle_visit(ip, ua, meta):
    if not ip or BOT_RE.search(ua or ""):
        return

    today = date.today().isoformat()
    with _lock:
        seen = _load_seen()
        if seen.get(ip) == today:
            return  # already notified for this IP today
        seen[ip] = today
        seen = {k: v for k, v in seen.items() if v == today}  # prune old days
        _save_seen(seen)

    g = _geo(ip)
    if g.get("status") == "success":
        loc = ", ".join(p for p in (g.get("city"), g.get("regionName"),
                                    g.get("country")) if p) or "unknown"
    else:
        loc = "unknown (%s)" % g.get("message", "lookup failed")

    lat, lon = g.get("lat"), g.get("lon")
    coords = "%s, %s" % (lat, lon) if lat is not None else "-"
    mapurl = ("https://www.google.com/maps?q=%s,%s" % (lat, lon)
              if lat is not None else "-")
    flags = ", ".join(k for k in ("mobile", "proxy", "hosting") if g.get(k)) or "none"

    body = (
        "New visitor on %s\n\n"
        "Location : %s\n"
        "IP       : %s\n"
        "ISP/Org  : %s\n"
        "Coords   : %s\n"
        "Map      : %s\n"
        "Timezone : %s\n"
        "Flags    : %s\n\n"
        "Page     : %s\n"
        "Referrer : %s\n"
        "Client TZ: %s\n"
        "Language : %s\n"
        "Screen   : %s\n"
        "Browser  : %s\n"
        "Time     : %s\n"
    ) % (
        CFG["SITE"], loc, ip,
        g.get("isp") or g.get("org") or "-",
        coords, mapurl, g.get("timezone") or "-", flags,
        meta.get("url", "-"), meta.get("ref", "-"), meta.get("tz", "-"),
        meta.get("lang", "-"), meta.get("screen", "-"), ua or "-",
        meta.get("ts", "-"),
    )

    try:
        _send_mail("\U0001F440 Visitor from %s" % loc, body)
        print("MAILED visit from %s (%s)" % (ip, loc), flush=True)
    except Exception as e:
        print("MAIL ERROR:", e, flush=True)


class Handler(BaseHTTPRequestHandler):
    def _no_content(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _client_ip(self):
        xff = self.headers.get("X-Forwarded-For", "")
        if xff:
            return xff.split(",")[0].strip()
        return self.client_address[0]

    def _dispatch(self, meta):
        ip = self._client_ip()
        ua = self.headers.get("User-Agent", "")
        threading.Thread(target=_handle_visit, args=(ip, ua, meta), daemon=True).start()
        self._no_content()

    def do_GET(self):
        if self.path.startswith("/track"):
            self._dispatch({})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if not self.path.startswith("/track"):
            self.send_response(404)
            self.end_headers()
            return
        meta = {}
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if 0 < n < 5000:
                meta = json.loads(self.rfile.read(n).decode("utf-8", "ignore"))
        except Exception:
            meta = {}
        self._dispatch(meta if isinstance(meta, dict) else {})

    def log_message(self, *args):
        pass  # silence default request logging; we print our own


if __name__ == "__main__":
    print("student-track listening on %s:%s -> %s" % (LISTEN[0], LISTEN[1], CFG["MAIL_TO"]), flush=True)
    ThreadingHTTPServer(LISTEN, Handler).serve_forever()
