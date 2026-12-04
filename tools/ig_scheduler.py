"""ig_scheduler.py - run every 10 min (Windows Task Scheduler). Posts due trial reels, pulls insights, writes REPORT.md.

ready/schedule.json: [{"id": "R1A", "file": "...mp4", "at": "2026-11-30T13:00", "caption": "...", "lever": "scenario"}]
ready/posted.json : state (media ids, permalinks, insights snapshots). Never re-posts an id.
"""
import csv, datetime as dt, json, os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ig_api

ROOT = ig_api.ROOT
READY = os.path.join(ROOT, "ready")
SCHED = os.path.join(READY, "schedule.json")
STATE = os.path.join(READY, "posted.json")
LOG = os.path.join(ROOT, "logs", "scheduler.log")
MAX_LATE_H = 3          # skip (don't post) if the PC was off and we're >3 h late; it gets re-planned
INSIGHT_AT_H = (24, 48, 72)


def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line); open(LOG, "a", encoding="utf-8").write(line + "\n")


def load(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def save(p, data):
    tmp = p + ".tmp"; json.dump(data, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.replace(tmp, p)


def replan(sched, state):
    """If setup finished late (or the PC was off), shift every unposted item forward by whole days
    so the A/B/C spacing is kept, instead of skipping posts."""
    now = dt.datetime.now()
    pending = [i for i in sched if i["id"] not in state]
    if not pending:
        return False
    first = min(dt.datetime.fromisoformat(i["at"]) for i in pending)
    late_h = (now - first).total_seconds() / 3600
    if late_h <= MAX_LATE_H:
        return False
    days = int(late_h // 24) + 1
    for i in pending:
        i["at"] = (dt.datetime.fromisoformat(i["at"]) + dt.timedelta(days=days)).isoformat(timespec="minutes")
    save(SCHED, sched)
    log(f"replanned {len(pending)} pending posts +{days} day(s); next {min(i['at'] for i in pending)}")
    return True


def post_due(sched, state):
    now = dt.datetime.now()
    for item in sched:
        prev = state.get(item["id"])
        if prev and not (prev.get("status") == "error" and prev.get("tries", 1) < 4):
            continue  # posted/missed/posting, or failed 4 times
        tries = (prev or {}).get("tries", 0)
        at = dt.datetime.fromisoformat(item["at"])
        if at > now:
            continue
        if (now - at).total_seconds() > MAX_LATE_H * 3600:
            state[item["id"]] = {"status": "missed", "at": item["at"]}; log(f"{item['id']} missed (PC off?)"); continue
        log(f"posting {item['id']} {item['file']}")
        state[item["id"]] = {"status": "posting", "at": item["at"]}; save(STATE, state)
        try:
            video = os.path.join(READY, item["file"])
            cover = os.path.join(READY, item["cover"]) if item.get("cover") else None
            for need in [item["file"]] + ([item["cover"]] if cover else []):
                if not os.path.exists(os.path.join(READY, need)) and os.environ.get("GITHUB_ACTIONS"):  # cloud: media live as release assets
                    import subprocess
                    subprocess.run(["gh", "release", "download", "reels", "-p", need, "-D", READY, "--clobber"], check=True)
            res = ig_api.post_trial(video, item["caption"],
                                    graduation=item.get("graduation", "MANUAL"), thumb_offset_ms=item.get("thumb_offset", 0), log=log,
                                    cover=cover)
            state[item["id"]] = {"status": "posted", "at": item["at"], "posted_at": now.isoformat(timespec="minutes"),
                                 "lever": item.get("lever"), "file": item["file"], **res, "insights": {}}
            log(f"posted {item['id']} -> {res.get('permalink')}")
        except (Exception, SystemExit) as ex:
            state[item["id"]] = {"status": "error", "at": item["at"], "error": str(ex)[:400], "tries": tries + 1}
            log(f"ERROR {item['id']}: {ex}\n{traceback.format_exc()[-600:]}")
        save(STATE, state)
        break  # one post per run; spacing is handled by the schedule


def pull_insights(state):
    now = dt.datetime.now()
    for k, s in state.items():
        if s.get("status") != "posted":
            continue
        age_h = (now - dt.datetime.fromisoformat(s["posted_at"])).total_seconds() / 3600
        for h in INSIGHT_AT_H:
            if age_h >= h and str(h) not in s["insights"]:
                s["insights"][str(h)] = ig_api.insights(s["media_id"]); log(f"insights {k} @{h}h: {s['insights'][str(h)]}")


def report(state):
    rows, by_reel = [], {}
    for k, s in sorted(state.items()):
        ins = {}
        for h in ("72", "48", "24"):
            if s.get("insights", {}).get(h):
                ins = dict(s["insights"][h]); ins["_h"] = h; break
        rows.append((k, s, ins)); by_reel.setdefault(k[:2], []).append((k, s, ins))
    out = ["# Trial Reels report (auto-generated)", f"Updated {dt.datetime.now():%d %b %Y %H:%M}", "",
           "| id | lever | status | views | reach | skip % | avg watch s | shares | saves | follows* | link |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s, i in rows:
        aw = i.get("ig_reels_avg_watch_time"); aw = round(aw / 1000, 1) if isinstance(aw, (int, float)) else ""
        out.append(f"| {k} | {s.get('lever','')} | {s.get('status')}{(' @'+i['_h']+'h') if i else ''} | {i.get('views','')} | {i.get('reach','')} | "
                   f"{i.get('reels_skip_rate','')} | {aw} | {i.get('shares','')} | {i.get('saved','')} | | {s.get('permalink','')} |")
    out += ["", "*follows per reel aren't in the API: read them in the app (Insights on each trial).", "", "## Winners (need all 3 versions at 48 h+)"]
    for reel, items in sorted(by_reel.items()):
        done = [(k, s, i) for k, s, i in items if i and i.get("_h") in ("48", "72")]
        if len(done) < 3:
            continue
        def score(x):
            i = x[2]; skip = i.get("reels_skip_rate") or 100; aw = i.get("ig_reels_avg_watch_time") or 0
            return (-(skip), aw, i.get("shares") or 0)
        best = max(done, key=score)
        out.append(f"- **{reel}: {best[0]} ({best[1].get('lever')})** wins → share it to everyone in the app (Trial reel → Share to everyone).")
    open(os.path.join(READY, "REPORT.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")


def main():
    sched, state = load(SCHED, []), load(STATE, {})
    import re
    if not os.path.exists(ig_api.ENV) or not re.search(r"^IG_TOKEN=\S+", open(ig_api.ENV, encoding="utf-8").read(), re.M):
        return  # not connected yet: stay idle, nothing gets marked missed
    try:
        replan(sched, state)
        post_due(sched, state)
        pull_insights(state)
        try:
            import ig_autoreply
            ig_autoreply.run(log=log)
        except Exception as ex:
            log(f"autoreply failed: {str(ex)[:300]}")
    finally:
        save(STATE, state); report(state)


if __name__ == "__main__":
    main()
