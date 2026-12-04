"""ig_autoreply.py - our own comment-to-DM (replaces LinkPlease, owner 2 Dec).

Every scheduler run: read new comments on recent posts/reels; when a comment has a reel keyword:
  1. reply publicly, human-like, tagging the person
  2. send a private reply DM (Instagram "private replies", allowed within 7 days) with THAT reel's freebie
One keyword = one resource (owner rule). State in ready/replied.json so nobody is answered twice.
Note: Instagram hides some comments from all apps (private/new accounts, filtered); those can't be answered.
"""
import datetime as dt, json, os, random, re
import ig_api

ROOT = ig_api.ROOT
STATE = os.path.join(ROOT, "ready", "replied.json")
POSTED = os.path.join(ROOT, "ready", "posted.json")
MAX_AGE_H = 72
ME = "ishaantrys"
FOLLOW = "Every reel I post comes with a free resource like this. Follow @ishaantrys so you don't miss the next one 🤝"
HI = "Hey, Ishaan here 👋 Thank you for commenting, it genuinely means a lot."

RES = {
    "R1": dict(keys=["professional portfolio", "professional", "potfolio", "portfollio", "profesional"],
               url="https://docs.google.com/document/d/1WUXOhPH8p842hk79IbWzh-cdhSJxcZvrsI0PsA3reRs/view",
               body="I know how it feels when a client asks for \"just a free sample\" and then disappears. I've been there too.\n\n"
                    "Here's my Professional Portfolio Guide: the free sites to build it on (Behance, Canva, Contra and more) and exactly how to build a portfolio that makes clients say yes without you working for free:"),
    "R2": dict(keys=["portfolio website", "website", "websites", "web site"],
               url="https://docs.google.com/document/d/1RsULL98-vFJBp7SFkqBqnRCRiQmZ_6rqsoKX0iZ652w/view",
               body="Clients decide in seconds, and a Google Drive link quietly tells them you're not serious, even when your work is great.\n\n"
                    "Here are the free websites where you can show your work like a real professional:"),
    "R3": dict(keys=["invoice", "invoices", "invoce", "invoise"],
               url="https://docs.google.com/document/d/1aJ5yPkjfyevyIcnGD4y5KI2MSK4_qM7ZfwBOqCZXi3I/view",
               body="Nothing says \"I'm a real professional\" like a clean invoice with your logo, and clients pay faster when everything is clear.\n\n"
                    "Here's the free invoice website I use, plus the checklist every invoice needs:"),
    "R4": dict(keys=["instagram proposal", "proposal", "proposel", "purposal"],
               url="https://docs.google.com/document/d/17u5mg0_Q2ofaplcWiKPe04tuA9iHPK1dyxLKSNHnc1Q/view",
               body="I know how it feels to send DM after DM and hear nothing back. Most of the time it's not you, it's the message.\n\n"
                    "Here's the exact proposal framework I use, with a real example you can copy:"),
    "R5": dict(keys=["sales call", "sales", "sale"],
               url="https://docs.google.com/document/d/1kKEdE2AhwzS072GbRYSrSkr3eEgdK9df3jZOByL2hcM/view",
               body="Getting on a call with a great client and not knowing what to say next is the worst feeling. Good sales isn't talking more, it's asking the right questions.\n\n"
                    "Here's my exact list of sales call questions, step by step:"),
    "F1": dict(keys=["fiverr", "fiver", "fivver", "fivrr", "fiverr guide"],
               url="https://docs.google.com/document/d/14DlQrXD4e2yaOZX5PUvBnjw2qaEeV2o4JjyW4iu1Cw8/view",
               body="Everyone says Fiverr is saturated and only pays $5. It isn't, if you set it up like a professional.\n\n"
                    "Here's my Fiverr Starter Guide: how to build a gig that sells and how I get clients there, step by step:"),
    "F2": dict(keys=["pricing", "price", "prising", "pricng", "prices"],
               url="https://docs.google.com/document/d/1JZV5srUHqpAdg-s5tL6j8HbVu_7M_Ipal00_YrhmxE4/view",
               body="Getting ghosted after you deliver the final file is the worst feeling. It doesn't have to happen.\n\n"
                    "Here's my guide on how to price your work and get paid safely, with the exact messages to send:"),
}
PUBLIC = [
    "Hey @{u}, just sent it to your DMs 📩 check your message requests if you don't see it!",
    "@{u} done! Sent it to your inbox, hope it helps 🙌",
    "Sent 📩 @{u}, check your DMs (or message requests)",
    "@{u} it's in your DMs now, let me know what you think 🙏",
]


def load(p, d):
    return json.load(open(p, encoding="utf-8-sig")) if os.path.exists(p) else d


def pick_resource(text, reel):
    t = " " + re.sub(r"[^a-z ]", " ", text.lower()) + " "
    hits = sorted(((len(k), rid) for rid, r in RES.items() for k in r["keys"] if f" {k} " in t), reverse=True)
    if hits:
        return hits[0][1]
    if " portfolio " in t or " potfolio " in t:  # bare "portfolio": follow the reel it was left on
        return reel if reel in ("R1", "R2") else "R1"
    return None


def dm_text(rid):
    r = RES[rid]
    return f"{HI}\n\n{r['body']}\n{r['url']}\n\n{FOLLOW}"


def run(log=print):
    if os.path.exists(os.path.join(ROOT, "ready", "AUTOREPLY_OFF")):
        return  # paused while LinkPlease per-post automations are being tested (2 Dec)
    e = ig_api.env(); tok = e["IG_TOKEN"]; uid = e.get("IG_USER_ID")
    state = load(STATE, {})
    reel_of = {s.get("media_id"): k[:2] for k, s in load(POSTED, {}).items() if s.get("media_id")}
    now = dt.datetime.now(dt.timezone.utc)
    media = ig_api.call("GET", f"{uid}/media", tok,
                        params={"fields": "id,timestamp,comments_count,permalink", "limit": 25}).get("data", [])
    changed = False
    hidden = []
    for m in media:
        try:
            comments = ig_api.call("GET", f"{m['id']}/comments", tok,
                                   params={"fields": "id,text,username,timestamp,replies{id}", "limit": 50}).get("data", [])
        except Exception as ex:
            log(f"autoreply: comments {m['id']} failed {str(ex)[:120]}"); continue
        seen = len(comments) + sum(len((c.get("replies") or {}).get("data", [])) for c in comments)
        age_d = (now - dt.datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))).days
        if age_d <= 7 and (m.get("comments_count") or 0) > seen:
            hidden.append(f"- {m['comments_count'] - seen} comment(s) Instagram hides from apps on {m.get('permalink')} "
                          f"(posted {m['timestamp'][:10]}): open it and reply + DM by hand")
        for c in comments:
            cid = c["id"]
            if cid in state or (c.get("username") or "").lower() == ME:
                continue
            age_h = (now - dt.datetime.fromisoformat(c["timestamp"].replace("+0000", "+00:00"))).total_seconds() / 3600
            if age_h > MAX_AGE_H:
                continue
            rid = pick_resource(c.get("text", ""), reel_of.get(m["id"]))
            if not rid:
                continue
            rec = {"media": m["id"], "user": c.get("username"), "text": c.get("text", "")[:100], "res": rid,
                   "at": now.isoformat(timespec="minutes")}
            try:
                ig_api.call("POST", f"{uid}/messages", tok,
                            json={"recipient": {"comment_id": cid}, "message": {"text": dm_text(rid)}})
                rec["dm"] = "sent"
            except Exception as ex:
                rec["dm"] = "error: " + str(ex)[:200]
            try:
                ig_api.call("POST", f"{cid}/replies", tok,
                            params={"message": random.choice(PUBLIC).format(u=c.get("username") or "")})
                rec["reply"] = "sent"
            except Exception as ex:
                rec["reply"] = "error: " + str(ex)[:200]
            state[cid] = rec; changed = True
            log(f"autoreply {rid} @{rec['user']} '{rec['text'][:40]}' dm={rec['dm'][:40]} reply={rec['reply'][:40]}")
    hp = os.path.join(ROOT, "ready", "HIDDEN_COMMENTS.md")
    body = "# Comments the API can't see (answer by hand)\n\n" + ("\n".join(hidden) if hidden else "None right now.") + "\n"
    if not os.path.exists(hp) or open(hp, encoding="utf-8").read() != body:
        open(hp, "w", encoding="utf-8").write(body)
    if changed:
        tmp = STATE + ".tmp"; json.dump(state, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.replace(tmp, STATE)


if __name__ == "__main__":
    run()
