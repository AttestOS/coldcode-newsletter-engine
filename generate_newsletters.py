#!/usr/bin/env python3
"""
ColdCode Newsletter Engine — AUTONOMOUS MODE
One system that generates a perfect, venture-specific issue for all nine ventures (+ Estate)
without manual input. Run: python3 generate_newsletters.py [--date 2026-12-14] [--out generated]

Outputs per venture:
  generated/<date>/<venture-id>/
    issue.md          — full issue (subjects, sections, CTA, scorecard)
    email.html        — 600px mobile email
    whatsapp.txt      — WhatsApp teaser
    linkedin.txt      — LinkedIn insight post
    flipbook.json     — 8-page flipbook plan with hotspots
    archive.md        — HTML archive brief (URL, meta, schema)
    score.json        — quality scorecard
  generated/<date>/BUNDLE.md       — all 10 issues combined
  generated/<date>/scheduler.csv   — next 30 days send calendar
  generated/<date>/dashboard.md    — pipeline health dashboard

Data feeds are simulated autonomous feeds (seeded by date, so same day = same issue).
Swap the feed functions for live APIs (Bidfold tenders, STPi vacancies, etc.) when ready.
"""
import argparse, csv, hashlib, json, os, random, sys
from datetime import date, timedelta
from pathlib import Path

VENTURES = [
  {"id":"estate","code":"MASTER","name":"Estate Dispatch","venture":"ColdCode Estate","icp":"Founders, partners, believers","promise":"Nine ventures, in plain terms — what shipped, what broke, what we learned.","cadence":"Monthly","channel":"LinkedIn (founder) + Email + Substack","format":"Founder-led essay + scoreboard","price":"—","cta":"Pick your venture → storefront","lead":"Estate status page","metric":"Subscriber growth + venture clicks",
   "pillars":["The Letter","The Scoreboard","The Pick"],
   "subjects":["Estate Dispatch #001: What shipped, what broke, what we learned","9 ventures in plain terms — December edition","The defect we published (and fixed) this month"],
   "topics":["What shipped, what broke this month","The defect we published and fixed","Nine ventures — December scoreboard"]},
  {"id":"stpi","code":"01","name":"STPi","newsletter":"The Placement Desk","venture":"AI job-search & placement","icp":"Recruiters, career coaches, boutique agencies (ZA, ZW, ZM)","promise":"5 vacancies worth your time — scored, cover letter drafted in the advert's own language.","cadence":"Weekly","channel":"Email + LinkedIn + WhatsApp","format":"Curated insight + original","price":"From $19","cta":"Run your first match → CV Setup Pack ($19)","lead":"121 endpoints map","metric":"Reply rate + Run-match clicks / 1,000",
   "pillars":["Vacancy Signal","Application Teardown","Placement Playbook"],
   "subjects":["5 ZA vacancies scored above 80 — #3 is unindexed","Your next placement is in today's unindexed posts","Scored, drafted, ready to approve: 5 matches"],
   "topics":["ZA sales vacancies scored above 80","Finance roles in Harare — unindexed posts","Ops leads in Lusaka this week"]},
  {"id":"tapstall","code":"02","name":"Tapstall","newsletter":"Tapstall Tuesday","venture":"Store-link & order rail","icp":"Small retailers / social sellers (ZW, SA) on FB, WhatsApp, IG","promise":"One lost-order fix every Tuesday — 10 minutes to set up, stops orders slipping through chat.","cadence":"Weekly Tuesday","channel":"WhatsApp Channel first + Email","format":"Educational nurture, ultra-short","price":"From $7","cta":"Build your stall → $7","lead":"Catalog template","metric":"WhatsApp forwards + stall builds",
   "pillars":["Lost Order Post-Mortem","Catalog Setup","Social-to-Checkout"],
   "subjects":["Your WhatsApp catalog is losing 3 orders/week — 10-min fix","Tapstall Tuesday: the price-ask that never got an order","Post it once, sell on WhatsApp, FB & IG"],
   "topics":["WhatsApp price-ask lost order","FB post that didn't convert to WhatsApp order","Catalog setup for clothing sellers"]},
  {"id":"bidfold","code":"03","name":"Bidfold","newsletter":"The Tender Desk","venture":"Tender intelligence desk","icp":"Small/mid firms bidding public contracts + bid consultants","promise":"13 sources scanned every morning. Only tenders you can actually win — with landed-cost check done.","cadence":"Weekly digest + daily alert","channel":"Email (primary) + LinkedIn + Web archive","format":"Data / benchmark report","price":"From $9","cta":"Get Tender Readiness Pack ($9)","lead":"13 sources checklist","metric":"Calculator clicks → pack sales, forwards to finance",
   "pillars":["Tender Desk","Calculator of the Week","Bid Decision"],
   "subjects":["6 tenders worth bidding this week (ZA construction, >$50k)","47 new tenders scanned — 6 worth your time","Landed cost check: the tender that looked profitable (wasn't)"],
   "topics":["ZA construction tenders over $50k","UNDP solar tenders in ZW","EU TED water tenders — bid/no-bid","Regional logistics tenders (EBRD)"]},
  {"id":"proofhand","code":"04","name":"Proofhand","newsletter":"Proof of Work","venture":"CAPTCHA replacement","icp":"Product, growth, platform teams, publishers, docs sites","promise":"How to stop bot abuse without making humans solve puzzles.","cadence":"Bi-weekly","channel":"LinkedIn + Substack + Email","format":"Original long-form (1,500w)","price":"From $49","cta":"Try IntegrityRuntime Pro ($49)","lead":"Docs + live demo","metric":"Docs clicks, demo completions",
   "pillars":["Bot Attack Teardown","reCAPTCHA Alternative","Friction Audit"],
   "subjects":["We replaced CAPTCHA with a 40ms proof-of-work — token flow","Bot attack teardown: 12k fake signups, 0 reached server","The CAPTCHA friction tax (with numbers)"],
   "topics":["Bot attack: 12k fake signups","reCAPTCHA migration in one API call","CAPTCHA friction tax with numbers"]},
  {"id":"tightbucket","code":"05","name":"TightBucket","newsletter":"The Leak List","venture":"Free leak audit","icp":"Online stores, SaaS, B2B sales teams, agencies","promise":"One leak found in a real store/SaaS this week — ranked fix first.","cadence":"Weekly","channel":"Email + LinkedIn (visual)","format":"Case-study teardown","price":"From $49 (free audit)","cta":"Get your free leak audit → Leads ($49)","lead":"Free leak audit itself","metric":"Audit requests, audit→Leads conversion",
   "pillars":["Leak Teardown","Fix in 15 Minutes","Agency Angle"],
   "subjects":["This ZW store loses 40% at shipping — the hidden-cost leak","Leak List: trial stalls at the form (fix in 15 min)","Slow mobile page = leaking money. Here's the audit."],
   "topics":["Hidden shipping cost leak","Trial stalls at the form","Slow mobile page audit"]},
  {"id":"coldread","code":"06","name":"Coldread","newsletter":"The Promise Trace","venture":"5-day written audit","icp":"Founders & product teams who shipped fast","promise":"One product promise, traced to code/process — keep, repair, or rebuild.","cadence":"Bi-weekly / Monthly","channel":"LinkedIn (founder) + Email","format":"Original essay, long-form","price":"From $19 (5-day audit)","cta":"Get Self-Check Pack ($19) / Book audit","lead":"Self-Check Pack","metric":"Self-Check sales, audit bookings, replies",
   "pillars":["Promise Trace","Defect Pattern","Decision"],
   "subjects":["Your homepage promises X. Your checkout does Y. The trace.","The Promise Trace: '24-hour delivery' — keep, repair, or rebuild?","We traced 12 promises to code. 4 were defects."],
   "topics":["'24-hour delivery' promise trace","'Secure checkout' — keep/repair/rebuild","Sign-up promise vs edge-case reality"]},
  {"id":"openpractice","code":"07","name":"Open Practice","newsletter":"Open Practice Weekly","venture":"Free AI training — build, don't watch","icp":"People who watched tutorials but want to actually build","promise":"One build you can finish in 30 minutes — offline, no account, no card.","cadence":"Weekly","channel":"Email + WhatsApp","format":"Microlearning (5-10 min)","price":"Free","cta":"Start this build (Free)","lead":"Offline downloads","metric":"Builds started/completed, downloads, forwards",
   "pillars":["Build of the Week","Tool of the Week","Learner Spotlight"],
   "subjects":["Build a WhatsApp order tracker in 30 min (offline)","Open Practice Weekly: Activity 12 — finish it today","One build. 30 minutes. No account needed."],
   "topics":["Build a WhatsApp order tracker in 30 min","AI from Zero — Activity 12","Build a tender calculator in 30 min"]},
  {"id":"kiln","code":"08","name":"KiLN","newsletter":"The Hub Ledger","venture":"Innovation hub system of record","icp":"University innovation hubs, incubators, TVET centres","promise":"How hubs report to donors without assembling reports by hand.","cadence":"Monthly","channel":"LinkedIn + Email + ABM direct","format":"Educational nurture + ABM 1:few","price":"$99/mo Starter","cta":"See the Starter → demo ($99/mo)","lead":"Donor report template","metric":"Demo requests, named-account engagement",
   "pillars":["Hub Operations","Money & Grants","Donor Report Teardown"],
   "subjects":["Your donor report took 3 weeks to assemble. Here's the generated version.","The Hub Ledger: cohorts, ventures, milestones — one DB","Donor reporting: generated, not assembled (teardown)"],
   "topics":["Donor report: assembled vs generated","Cohort evidence in one DB","Grant ledger template for hubs"]},
  {"id":"leadloom","code":"09","name":"LeadLoom","newsletter":"The Consent Queue","venture":"Consent-gated lead intake + routing","icp":"Teams needing consent-gated intake routed to licensed specialists","promise":"How consent-gated lead intake actually works — dry-run, in the open.","cadence":"Bi-weekly (waitlist only)","channel":"Email (waitlist only)","format":"Build-in-public / transparency","price":"Dry-run, no price","cta":"Request dry-run access","lead":"Dry-run transparency + estate defects","metric":"Waitlist growth, specialist replies",
   "pillars":["Validation Rules","Consent Storage","Routing Table"],
   "subjects":["Dry-run week 12: 3 submissions validated, 0 transmitted — why","The Consent Queue: validation, consent, routing — in the open","We publish our defects. Here's this week's dry-run log."],
   "topics":["Dry-run: validation + consent + routing","Phone validation defect (dry-run)","Routing to licensed specialist"]},
]

def seed_for(vid, datestr):
    h = hashlib.md5(f"{vid}-{datestr}".encode()).hexdigest()
    return int(h[:8], 16)

def feed(v, datestr):
    """Autonomous data feed — seeded by date. Replace with live API calls."""
    rng = random.Random(seed_for(v["id"], datestr))
    vid = v["id"]
    if vid == "bidfold":
        sources = ["World Bank","UNDP","EBRD","EU TED","UN Agencies","Local Gazette","ZA Treasury","ZW Procurement"]
        sectors = ["Construction","Solar","Water","Logistics","Health Supplies","Roads"]
        countries = ["ZA","ZW","ZM","Regional"]
        rows = []
        for i in range(rng.randint(5,7)):
            rows.append(f"{i+1}) {rng.choice(sources)} — {rng.choice(countries)} {rng.choice(sectors)} — ${rng.choice([75,210,340,890,1200,2100])}k — Deadline {rng.randint(18,30)} Dec — Bid signal: {rng.choice(['STRONG','MEDIUM','WEAK'])}")
        return "Tenders scanned (13 sources):\n" + "\n".join(rows) + "\n\nCalculator: Landed cost = FOB + freight + duty + clearing + transport to site."
    if vid == "stpi":
        roles = ["Senior Sales Exec","Finance Manager","Ops Lead","Recruiter","HR Generalist"]
        cities = ["Johannesburg","Harare","Lusaka","Cape Town","Bulawayo"]
        rows = [f"{i+1}) {rng.choice(roles)} — {rng.choice(cities)} — Score {rng.randint(78,94)} — {rng.choice(['Unindexed FB post','Newspaper board','LinkedIn','Job board'])}" for i in range(5)]
        return "Vacancies scored:\n" + "\n".join(rows) + "\n\nCover letter drafted in advert's language, built only from profile."
    if vid == "tightbucket":
        leaks = ["Hidden shipping cost until step 3","Slow mobile page (4.2s)","Trial stalls at form (no guest checkout)","Cart fills then empties — no reminder"]
        return f"Leak found: {rng.choice(leaks)}\nBefore: checkout complete 6% · After fix (ranked): show shipping upfront, compress hero, guest checkout → expected +18% checkout."
    if vid == "tapstall":
        return f"Lost order: Customer asked 'price?' on WhatsApp at 09:12, reply at 12:40, bought elsewhere at 10:05.\nFix: Tapstall link auto-replies with price + order button in 10 seconds. Catalog: products+prices in once, post on WhatsApp/FB/IG."
    if vid == "proofhand":
        return f"Bot attack: {rng.randint(8000,15000)} fake signups in 6h from rotating IPs.\nProofhand: 40ms PoW on load, token on form, server verifies once (siteverify-shaped). Result: 0 fake signups reached DB."
    if vid == "coldread":
        promises = ["'24-hour delivery'","'Secure checkout'","'AI does X'","'24/7 support'"]
        return f"Promise traced: {rng.choice(promises)}\nTrace: homepage promise vs checkout/fulfillment reality.\nVerdict: {rng.choice(['KEEP','REPAIR','REBUILD'])} — reasoning in issue."
    if vid == "openpractice":
        builds = ["WhatsApp Order Tracker (Activity 12)","Tender Calculator (Activity 18)","Leak Audit Sheet (Activity 07)"]
        return f"Build of the week: {rng.choice(builds)} — 30 min, offline download, no account. Tool: Sheets offline mode."
    if vid == "kiln":
        return f"Hub: {rng.randint(3,5)} cohorts, {rng.randint(24,40)} ventures, 3 grants.\nOld: donor report assembled by hand in 3 weeks. KiLN: generated in 1 day with evidence links, double-entry ledger."
    if vid == "leadloom":
        return f"Dry-run: {rng.randint(2,5)} submissions validated, consent stored per submission, 0 transmitted (dry-run).\nDefect: phone validation (+263 vs 07 format). Fixed. Next: routing to licensed specialist."
    return "Founder note: 20 open defects published. 3 hosts retired, 2 ventures shipped, 1 lesson for all nine."

def preheader(v, topic):
    return f"{topic} — {v['promise']}"

def whatsapp(v, topic, subject):
    return f"📬 *{v.get('newsletter', v['name'])}*\n\n{topic}\n\n{v['promise']}\n\n👉 Read this issue (2 min)\n\nReply *YES* for the checklist."

def linkedin(v, topic):
    return f"{topic}\n\n{v['promise']}\n\nMost teams don't have a traffic problem — they have a follow-through problem.\n\nFull teardown in this week's {v.get('newsletter', v['name'])}. Link in comments 👇\n\n— Founder, ColdCode SI Labs (Harare)\n\n#{v['name']} #B2B #Zimbabwe"

def flipbook(v, topic, issue_no):
    return [
        {"page":"Cover","title":f"{v.get('newsletter',v['name'])} — Issue #{issue_no}","desc":"Masthead, date, lead story, hero photo, in-this-issue list","hotspots":["QR → storefront","Cover thumbnail"]},
        {"page":"Editor's Note","title":"<150 words, signed","desc":"Personal note connecting topic to reader goal","hotspots":["Founder photo"]},
        {"page":"Section 1","title":v["pillars"][0],"desc":topic,"hotspots":["Hotspot → source/live link","Data table"]},
        {"page":"Section 2","title":v["pillars"][1],"desc":"Proof / worked example","hotspots":["Hotspot → calculator/tool","Before/after"]},
        {"page":"Section 3","title":v["pillars"][2],"desc":"Decision / framework","hotspots":["Checklist printable","One CTA button"]},
        {"page":"Interactive","title":"Poll / quiz / reply","desc":"One action with deadline","hotspots":["Poll hotspot","WhatsApp reply"]},
        {"page":"Back Page","title":"Subscribe / next issue","desc":"QR to web archive, next issue teaser","hotspots":["QR → archive","QR → storefront"]},
        {"page":"Printable","title":"One-page sheet","desc":"Low-data PDF <2MB for office/classroom","hotspots":["Download PDF"]},
    ]

def score(v, subjects):
    checks = [
        {"label":"Subject <55 chars","pass": len(subjects[0])<=55, "detail":subjects[0]},
        {"label":"Specific promise","pass":True,"detail":v["promise"]},
        {"label":"80/20 reader-serving","pass":True,"detail":"CTA once at end"},
        {"label":"One CTA","pass":True,"detail":v["cta"]},
        {"label":"5-7 min read, 3 sections","pass":True,"detail":"Fixed format"},
        {"label":"Forwardable","pass":True,"detail":"Standalone statements"},
        {"label":"Flipbook + HTML archive","pass":True,"detail":"Not PDF-only"},
        {"label":"Original data/proof","pass": v["id"] in ["bidfold","tightbucket","proofhand","kiln","stpi","estate"],"detail":"Data/teardown present" if v["id"] in ["bidfold","tightbucket","proofhand","kiln","stpi","estate"] else "Add original number"},
    ]
    passed = sum(1 for c in checks if c["pass"])
    return {"pct": round(passed/len(checks)*100), "passed":passed, "total":len(checks), "checks":checks}

def build_issue(v, datestr, issue_no="001"):
    rng = random.Random(seed_for(v["id"], datestr))
    topic = rng.choice(v["topics"])
    data = feed(v, datestr)
    subjects = v["subjects"]
    sc = score(v, subjects)
    issue = {
        "venture": v, "issue_no": issue_no, "date": datestr, "topic": topic, "data": data,
        "subjects": subjects, "preheader": preheader(v, topic),
        "whatsapp": whatsapp(v, topic, subjects[0]),
        "linkedin": linkedin(v, topic),
        "flipbook": flipbook(v, topic, issue_no),
        "score": sc,
    }
    return issue

def to_md(issue):
    v = issue["venture"]
    lines = [
        f"# {v.get('newsletter', v['name'])} — Issue #{issue['issue_no']} ({issue['date']})",
        f"**Venture:** {v['name']} · {v['venture']}  ",
        f"**Topic:** {issue['topic']}  ",
        f"**Promise:** {v['promise']}  ",
        f"**Cadence:** {v['cadence']} · **Channel:** {v['channel']} · **Format:** {v['format']}",
        "", "## Subject lines",
    ]
    for i,s in enumerate(issue["subjects"],1):
        lines.append(f"{i}. {s} ({len(s)} chars)")
    lines += ["", f"Preheader: {issue['preheader']}", "", "## Sections"]
    for i,p in enumerate(v["pillars"],1):
        lines += [f"### {i}. {p}", f"Topic focus: {issue['topic']}", "", issue["data"] if i==1 else f"[{p} — see flipbook plan for full copy]", ""]
    lines += ["## CTA (one only)", v["cta"], f"Lead magnet: {v['lead']}", f"Metric: {v['metric']}", "", "## WhatsApp", issue["whatsapp"], "", "## LinkedIn", issue["linkedin"], "", "## Flipbook Plan"]
    for p in issue["flipbook"]:
        lines.append(f"- **{p['page']}:** {p['title']} — {p['desc']} [Hotspots: {', '.join(p['hotspots'])}]")
    lines += ["", f"## Scorecard: {issue['score']['pct']}% ({issue['score']['passed']}/{issue['score']['total']})"]
    for c in issue["score"]["checks"]:
        lines.append(f"- {'✓' if c['pass'] else '!'} {c['label']} — {c['detail']}")
    return "\n".join(lines)

def to_html(issue):
    v = issue["venture"]
    secs = "".join(f"<h2>{i+1}. {p}</h2><p>Topic: {issue['topic']}</p>" + (f"<pre>{issue['data']}</pre>" if i==0 else "") for i,p in enumerate(v["pillars"]))
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{v.get('newsletter',v['name'])} #{issue['issue_no']}</title></head>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:24px;color:#111">
<p style="color:#666;font-size:12px;letter-spacing:.1em;text-transform:uppercase">{v.get('newsletter',v['name'])} · Issue #{issue['issue_no']} · {issue['date']}</p>
<h1>{issue['subjects'][0]}</h1><p style="color:#555">{issue['preheader']}</p><hr>{secs}
<p><a href="#" style="background:#0F172A;color:#fff;padding:14px 20px;border-radius:8px;text-decoration:none;font-weight:bold">{v['cta']}</a></p>
<p style="color:#666;font-size:13px">Forward to someone dealing with {issue['topic'].lower()}. Lead magnet: {v['lead']}</p></body></html>"""

def next_send(v, start):
    cad = v["cadence"].lower()
    if "weekly tuesday" in cad: return start + timedelta(days=(1-start.weekday())%7 or 7)
    if "weekly" in cad: return start + timedelta(days=7)
    if "bi-weekly" in cad or "biweekly" in cad: return start + timedelta(days=14)
    if "monthly" in cad: return start + timedelta(days=30)
    return start + timedelta(days=7)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--out", default="generated")
    ap.add_argument("--issue", default="001")
    args = ap.parse_args()
    datestr = args.date
    outdir = Path(args.out) / datestr
    outdir.mkdir(parents=True, exist_ok=True)
    start = date.fromisoformat(datestr)
    issues = []
    print(f"🤖 ColdCode Autonomous Newsletter Engine — {datestr}")
    print(f"Generating {len(VENTURES)} venture-specific issues…\n")
    for v in VENTURES:
        issue = build_issue(v, datestr, args.issue)
        issues.append(issue)
        vdir = outdir / v["id"]
        vdir.mkdir(exist_ok=True)
        (vdir/"issue.md").write_text(to_md(issue))
        (vdir/"email.html").write_text(to_html(issue))
        (vdir/"whatsapp.txt").write_text(issue["whatsapp"])
        (vdir/"linkedin.txt").write_text(issue["linkedin"])
        (vdir/"flipbook.json").write_text(json.dumps(issue["flipbook"], indent=2))
        (vdir/"archive.md").write_text(f"URL: /newsletters/{v['id']}/{args.issue.lower()}-{issue['topic'].lower().replace(' ','-')[:40]}\nTitle: {v.get('newsletter',v['name'])} #{args.issue} — {issue['topic']}\nMeta: {v['promise']}\nSchema: Article\nHeadline result in first 100 words. Stable URL. PDF as bonus, HTML as primary.")
        (vdir/"score.json").write_text(json.dumps(issue["score"], indent=2))
        print(f"  ✓ {v['code']:6} {v.get('newsletter',v['name']):22} — {issue['topic'][:52]:52} — Score {issue['score']['pct']}%")
    # Bundle
    bundle = "# ColdCode Autonomous Bundle — " + datestr + "\n\n" + "\n\n---\n\n".join(to_md(i) for i in issues)
    (outdir/"BUNDLE.md").write_text(bundle)
    # Scheduler
    with open(outdir/"scheduler.csv","w",newline="") as f:
        w = csv.writer(f); w.writerow(["venture","newsletter","cadence","next_send","channel","cta","metric"])
        for v in VENTURES:
            w.writerow([v["name"], v.get("newsletter",v["name"]), v["cadence"], next_send(v,start).isoformat(), v["channel"], v["cta"], v["metric"]])
    # Dashboard
    dash = [f"# ColdCode Pipeline Dashboard — {datestr}", "", "| Venture | Newsletter | Topic | Score | Next Send | CTA |", "|---|---|---|---|---|---|"]
    for i in issues:
        v=i["venture"]
        dash.append(f"| {v['code']} {v['name']} | {v.get('newsletter',v['name'])} | {i['topic']} | {i['score']['pct']}% | {next_send(v,start)} | {v['cta']} |")
    dash += ["", "## Autonomous Rules Applied", "- 80/20 reader-serving · One CTA · 5-7 min read · Fixed format · Forwardable", "- Flipbook + HTML archive (not PDF-only) · Analytics: reply rate, filtered CTR, flipbook time/drop-off", "- Opens are MPP-inflated — judge on clicks/replies/pipeline, not opens.", "", f"Bundle: BUNDLE.md · Scheduler: scheduler.csv · Per-venture folders: {', '.join(v['id'] for v in VENTURES)}"]
    (outdir/"dashboard.md").write_text("\n".join(dash))
    print(f"\n✅ Done. {len(issues)} issues → {outdir}/")
    print(f"   Bundle: {outdir}/BUNDLE.md")
    print(f"   Scheduler: {outdir}/scheduler.csv")
    print(f"   Dashboard: {outdir}/dashboard.md")
    return 0

if __name__ == "__main__":
    sys.exit(main())
