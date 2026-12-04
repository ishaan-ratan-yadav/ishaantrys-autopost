"""ig_api.py - post Instagram TRIAL REELS + read insights via the official Instagram API (Instagram Login).

Docs (v27.0): POST graph.instagram.com/{ig-user-id}/media with media_type=REELS, video_url, caption,
trial_params={"graduation_strategy": "MANUAL"|"SS_PERFORMANCE"}; poll status_code; POST media_publish.
video_url must be public: we expose ONE file through a short-lived Cloudflare quick tunnel and close it after.

Secrets live only in H:/claude/ishaantrys/.env (IG_TOKEN=...), written by Ishaan, never printed.
"""
import contextlib
import json, os, re, shutil, subprocess, sys, tempfile, threading, time
import http.server, socketserver
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".env")
API = "https://graph.instagram.com/v27.0"
REEL_METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
                "ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "reels_skip_rate"]


def env():
    vals = {}
    if os.path.exists(ENV):
        for line in open(ENV, encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                vals[k.strip()] = v.strip().strip('"')
    if not vals.get("IG_TOKEN"):
        sys.exit("No IG_TOKEN in " + ENV)
    return vals


def set_env(key, value):
    lines = open(ENV, encoding="utf-8").read().splitlines() if os.path.exists(ENV) else []
    lines = [l for l in lines if not l.startswith(key + "=")] + [f"{key}={value}"]
    open(ENV, "w", encoding="utf-8").write("\n".join(lines) + "\n")


FB_API = "https://graph.facebook.com/v27.0"


def api_for(token):
    """Instagram-login tokens (IGAA...) use graph.instagram.com; Unified/Facebook-login tokens (EAA...) use graph.facebook.com."""
    return FB_API if token.startswith("EAA") else API


def call(method, path, token, **kw):
    url = path if path.startswith("http") else f"{api_for(token)}/{path}"
    params = kw.pop("params", {}) or {}
    params["access_token"] = token
    r = requests.request(method, url, params=params, timeout=120, **kw)
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text[:500]}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", data)
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {json.dumps(err)[:600]}")
    return data


def me(token):
    return call("GET", "me", token, params={"fields": "user_id,username,account_type"})


def refresh_if_needed(e):
    """Long-lived tokens last ~60 days; refresh when older than 30 days."""
    last = float(e.get("IG_TOKEN_REFRESHED", "0") or 0)
    if e["IG_TOKEN"].startswith("EAA") or time.time() - last < 30 * 86400:  # EAA = system/user token, no IG refresh
        return e["IG_TOKEN"]
    try:
        d = call("GET", "https://graph.instagram.com/refresh_access_token", e["IG_TOKEN"],
                 params={"grant_type": "ig_refresh_token"})
        set_env("IG_TOKEN", d["access_token"]); set_env("IG_TOKEN_REFRESHED", str(int(time.time())))
        print("token refreshed")
        return d["access_token"]
    except Exception as ex:
        print("token refresh skipped:", str(ex)[:200])
        set_env("IG_TOKEN_REFRESHED", str(int(time.time())))
        return e["IG_TOKEN"]


# ---------- temporary public URL for one file ----------
class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def cloudflared_bin():
    for p in [shutil.which("cloudflared"), r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
              r"C:\Program Files\cloudflared\cloudflared.exe",
              os.path.join(ROOT, "tools", "bin", "cloudflared.exe")]:
        if p and os.path.exists(p):
            return p
    if sys.platform.startswith("linux"):  # cloud runner: fetch the official binary once
        p = os.path.join(tempfile.gettempdir(), "cloudflared")
        if not os.path.exists(p):
            r = requests.get("https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64", timeout=120)
            r.raise_for_status(); open(p, "wb").write(r.content); os.chmod(p, 0o755)
        return p
    sys.exit("cloudflared not found (winget install --id Cloudflare.cloudflared)")


class PublicFile:
    """Serve exactly one file over a Cloudflare quick tunnel; shut everything down on exit."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="igpub_")
        self.name = "reel_" + str(int(time.time())) + (os.path.splitext(self.path)[1].lower() or ".mp4")
        shutil.copy(self.path, os.path.join(self.dir, self.name))
        handler = lambda *a, **k: _Quiet(*a, directory=self.dir, **k)
        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
        port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.proc = subprocess.Popen([cloudflared_bin(), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        url, t0 = None, time.time()
        while time.time() - t0 < 60:
            line = self.proc.stdout.readline()
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line or "")
            if m:
                url = m.group(0); break
        if not url:
            self.__exit__(None, None, None); raise RuntimeError("tunnel did not start")
        self.url = f"{url}/{self.name}"
        host = url.split("//", 1)[1]
        self.ip = None
        for _ in range(45):  # wait until public DNS has the tunnel host (local DNS may lag)
            try:
                d = requests.get("https://cloudflare-dns.com/dns-query", params={"name": host, "type": "A"},
                                 headers={"accept": "application/dns-json"}, timeout=10).json()
                ips = [a["data"] for a in d.get("Answer", []) if a.get("type") == 1]
                if ips:
                    self.ip = ips[0]; break
            except Exception:
                pass
            time.sleep(2)
        time.sleep(5)
        return self.url

    def __exit__(self, *a):
        try: self.proc.terminate()
        except Exception: pass
        try: self.httpd.shutdown()
        except Exception: pass
        shutil.rmtree(getattr(self, "dir", ""), ignore_errors=True)


class _Opened:
    """Wrap an already-entered PublicFile so it still closes on exit."""
    def __init__(self, pf, url):
        self.pf, self.url = pf, url
    def __enter__(self):
        return self.url
    def __exit__(self, *a):
        self.pf.__exit__(*a)


# ---------- publishing ----------
def _serve(path):
    for attempt in range(3):  # quick tunnels sometimes fail to start: retry
        try:
            pf = PublicFile(path); return pf, pf.__enter__()
        except RuntimeError:
            if attempt == 2:
                raise
            time.sleep(15)


def post_trial(video, caption, graduation="MANUAL", thumb_offset_ms=0, log=print, publish=True, cover=None):
    """cover: optional path to a 1080x1920 JPEG used as the reel cover (cover_url); else the frame at thumb_offset_ms."""
    e = env(); token = refresh_if_needed(e)
    uid = e.get("IG_USER_ID") or str(me(token)["user_id"])
    pf, url = _serve(video)
    cpf, curl = _serve(cover) if cover and os.path.exists(cover) else (None, None)
    with _Opened(pf, url) as url, (_Opened(cpf, curl) if cpf else contextlib.nullcontext()):
        log(f"public url ready, creating container for {os.path.basename(video)}" + (f" + cover {os.path.basename(cover)}" if cpf else ""))
        body = {"media_type": "REELS", "video_url": url, "caption": caption, "thumb_offset": thumb_offset_ms,
                "trial_params": {"graduation_strategy": graduation}}
        if curl:
            body["cover_url"] = curl
        c = call("POST", f"{uid}/media", token, json=body)
        cid = c["id"]
        status = "IN_PROGRESS"
        for _ in range(60):  # up to ~10 min while Meta fetches + processes
            time.sleep(10)
            status = call("GET", cid, token, params={"fields": "status_code,status"}).get("status_code")
            if status in ("FINISHED", "ERROR", "EXPIRED"):
                break
        if status != "FINISHED":
            raise RuntimeError(f"container {cid} ended as {status}")
    if not publish:
        log(f"dry run OK: container {cid} FINISHED, not published")
        return {"container_id": cid, "status": status}
    pub =call("POST", f"{uid}/media_publish", token, json={"creation_id": cid})
    mid = pub["id"]
    info = call("GET", mid, token, params={"fields": "permalink,media_product_type,timestamp"})
    return {"media_id": mid, "container_id": cid, **info}


def insights(media_id):
    e = env(); token = e["IG_TOKEN"]; out = {}
    for m in REEL_METRICS:  # one at a time: metrics "in development" can fail individually
        try:
            d = call("GET", f"{media_id}/insights", token, params={"metric": m})
            for row in d.get("data", []):
                vals = row.get("values") or [{}]
                out[m] = row.get("total_value", {}).get("value", vals[0].get("value"))
        except Exception as ex:
            out[m] = None
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        e = env(); tok = e["IG_TOKEN"]
        if tok.startswith("EAA"):
            uid = e.get("IG_USER_ID") or "17841463966952045"
            d = call("GET", uid, tok, params={"fields": "username,id"}); d["user_id"] = d["id"]
        else:
            d = me(tok)
        set_env("IG_USER_ID", str(d["user_id"]))
        print("connected:", d.get("username"), d.get("account_type", ""), "via", api_for(tok))
        lim = call("GET", f"{d['user_id']}/content_publishing_limit", tok, params={"fields": "quota_usage,config"})
        print("publishing quota:", lim.get("data"))
    elif cmd == "dryrun":  # upload + process one video as a trial container, never publish
        print(post_trial(sys.argv[2], "dry run", publish=False, cover=sys.argv[3] if len(sys.argv) > 3 else None))
    elif cmd == "insights":
        print(json.dumps(insights(sys.argv[2]), indent=1))
