# Adds the F3-F16 trial reels to ready/schedule.json (5 Dec 2026).
# Plan: 2 a day at 1:00 pm + 9:30 pm IST (the two slots with the most plays in batch 1), right after F1/F2.
import json, os

HT = "#freelancing #freelancer #freelancetips #fiverr #freelancingindia"
SHARE = "Send this to a freelancer friend who needs it, and follow for more."

def cap(hook, body, cta):
    return f"{hook}\n\n{body}\n\n{cta}\n{SHARE}\n\n{HT}"

ITEMS = [
 ("F5", "F5_noreply_ig.mp4", "2026-12-06T21:30", 400, cap(
  "Cold emails ka reply nahi aata? 📩 (cold email tips for freelancers)",
  "2 problems: volume aur content. Roz kam se kam 50 emails bhejo, 1-2 month tak. Aur mail mein proof of work dikhao, warna koi reply kyun karega?",
  "Comment \"EMAIL\" and I'll DM you my cold email script.")),
 ("F12", "F12_pfp_ig.mp4", "2026-12-07T13:00", 400, cap(
  "Clients tumhe seriously nahi lete? Profile picture check karo 👀 (freelancer profile tips)",
  "First impression = profile picture. Face clear nahi, background ajeeb? Ek free tool se achhi photo upload karo aur background change karo.",
  "Comment \"PROFILE PICTURE\" and I'll DM you the link.")),
 ("F3", "F3_raiseprice_ig.mp4", "2026-12-07T21:30", 400, cap(
  "Apna price kab increase karna chahiye? 💸 (freelance pricing tips)",
  "Jab haath mein already projects hain, naye client ko 2x bolo. Woh mana kare toh bhi koi dikkat nahi. Aur har 4-5 months mein price badhao.",
  "Comment \"PRICING\" and I'll DM you the details.")),
 ("F8", "F8_subcontract_ig.mp4", "2026-12-08T13:00", 400, cap(
  "Ek saath 1000s of projects kaise lein? 🤯 (subcontracting for freelancers)",
  "Agencies yahi karti hain: lead lo, client ki need samjho, aur kisi achhe banda se project karwao. Income badhti hai, par risky hai. Quality kharab hui toh client gaya.",
  "Comment \"SUBCONTRACTING\" and I'll DM you the doc.")),
 ("F11", "F11_dmformula_ig.mp4", "2026-12-08T21:30", 400, cap(
  "Outreach ka zero reply? Ye message formula use karo ✍️ (client outreach tips)",
  "Line 1: compliment. Line 2: I help X do Y with Z. Line 3: your experience. Last line: thank you + naam. Jitna short message, utna zyada reply.",
  "Save this for your next outreach.")),
 ("F4", "F4_igclients_ig.mp4", "2026-12-09T13:00", 400, cap(
  "Instagram pe clients dhoondhne ke 3 unique ways 🔍 (find clients on Instagram)",
  "1: niche ke hashtags jo sirf wahi log use karte hain. 2: \"similar accounts\" button. 3: kisi ke followers mein apna keyword search karo.",
  "Save this and share it with a freelancer friend.")),
 ("F13", "F13_portfolio_ig.mp4", "2026-12-09T21:30", 400, cap(
  "Zero clients? Phir bhi portfolio banao 💼 (freelance portfolio tips)",
  "Portfolio resume nahi hai. Ek imaginary client pick karo, 3-4 projects banao, aur jab koi portfolio maange, share kar do.",
  "Comment \"BEST PORTFOLIO\" and I'll DM you the details.")),
 ("F6", "F6_cheaprate_ig.mp4", "2026-12-10T13:00", 400, cap(
  "Cheap rates pe clients kho rahe ho? 🏷️ (freelance pricing tips)",
  "Sab sabse sasta pitch karte hain. Stand out karna hai toh zyada rate bolo, client curious hoga aur sunega. Bas price tumhare work ke saath justified ho.",
  "Save this before your next quote.")),
 ("F9", "F9_contract_ig.mp4", "2026-12-10T21:30", 250, cap(
  "Clients unlimited revisions maangte hain? 📝 (freelance contract tips)",
  "Real contract use karo jo pros use karte hain: max free revisions, scope of work, aur extra work ka extra charge, sab clearly likho.",
  "Comment \"CONTRACT\" and I'll DM you the details.")),
 ("F10", "F10_linkedinsearch_ig.mp4", "2026-12-11T13:00", 400, cap(
  "Kya koi tumhare role ke liye hire kar raha hai? 🔎 (find clients on LinkedIn)",
  "LinkedIn search mein wahi likho jo recruiter likhega: \"looking for video editor\". Koi aur service? Uska keyword daalo. Freelance projects ya full-time role, dono mil sakte hain.",
  "Save this and try it today.")),
 ("F7", "F7_favcreators_ig.mp4", "2026-12-11T21:30", 400, cap(
  "Apne favourite creators ke saath kaam kaise karein? 🎬 (get YouTube clients)",
  "Creator YouTube pe hai? Unka business email dhoondho aur ek professional mail bhejo. Maine aise bahut clients close kiye hain.",
  "Comment \"EMAIL\" and I'll DM you the document.")),
 ("F16", "F16_enoughleads_ig.mp4", "2026-12-12T13:00", 400, cap(
  "Freelancer mistake no. 1: enough leads nahi hain 📉 (freelancing mistakes)",
  "Kam leads = sales call pe desperate aur pushy lagoge. Enough leads ho toh aaram se leads ko clients mein convert karo.",
  "Comment \"LEADS\" and I'll share some resources.")),
 ("F15", "F15_adobepodcast_ig.mp4", "2026-12-12T21:30", 400, cap(
  "Bina mic ke studio jaisi awaaz 🎙️ (free AI tool for creators)",
  "Adobe Podcast pe jao, audio upload karo, download karo. Bas itna.",
  "Comment \"ADOBE PODCAST\" and I'll DM you the link.")),
 ("F14", "F14_transform_ig.mp4", "2026-12-13T13:00", 400, cap(
  "Apna freelancing transform karo in 3 steps 🚀 (freelancing roadmap)",
  "1: leads, multiple channels se. 2: sales, professional messages + contract. 3: delivery. Uske baad sab experience hai.",
  "Save this roadmap.")),
]

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schedule.json")
d = json.load(open(p, encoding="utf-8"))
have = {x["id"] for x in d}
for i, f, at, th, c in ITEMS:
    assert os.path.exists(os.path.join(os.path.dirname(p), f)), f
    if i in have: continue
    d.append({"id": i, "file": f, "at": at, "lever": "v2-fbatch", "graduation": "MANUAL", "thumb_offset": th, "cover": f"{i}_cover.jpg", "caption": c})
json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print(len(d), "items")
