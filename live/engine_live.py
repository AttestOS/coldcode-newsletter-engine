#!/usr/bin/env python3
"""
ColdCode Live Newsletter Engine — Orchestrator
Pulls REAL data each morning (Bidfold 13 sources, STPi 121 endpoints, TightBucket live audit,
Open Practice facts.json, Estate facts.json), generates venture-specific issues, validates,
and writes to dist/ for Cloudflare Pages deployment.

Run locally:  python3 -m live.engine_live --date 2026-12-14
Run in GitHub Actions: scheduled daily 06:00 UTC (see .github/workflows/newsletter-engine.yml)
Env (temp creds — GitHub Secrets, NEVER in repo):
  CF_API_TOKEN, CF_ACCOUNT_ID_OPENPRACTICE, GH_TOKEN,
  STPI_API_URL, STPI_API_KEY, TIGHTBUCKET_API_URL, TIGHTBUCKET_API_KEY (optional, private APIs)
"""
import argparse, csv, json, os, sys, html
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from live.feeds.bidfold import get_bidfold_live
from live.feeds.stpi import get_stpi_live
from live.feeds.tightbucket import get_tightbucket_live
from live.feeds.openpractice import get_openpractice_live
from live.feeds.kiln import get_kiln_live

# Reuse autonomous generator for issue building
sys.path.insert(0, str(Path(__file__).parent.parent))
import importlib.util
spec = importlib.util.spec_from_file_location("gen", Path(__file__).parent.parent / "generate_newsletters.py")
gen = importlib.util.module_from_spec(spec)
# Don't exec main — just import VENTURES/build helpers by reading file? Simpler: duplicate minimal build here
# We import VENTURES via exec of the file's top section
import re
text = (Path(__file__).parent.parent / "generate_newsletters.py").read_text()
# Extract VENTURES by exec in isolated namespace (safe: only data)
ns = {}
exec(text.split("def seed_for")[0], ns)
VENTURES = ns["VENTURES"]

def build_live_issue(v, datestr, live_data, issue_no="001"):
    # Pick topic from live data where possible
    topic = "Source feed not connected; editorial review required"
    if v["id"] == "bidfold" and live_data.get("bidfold",{}).get("tenders"):
        t = live_data["bidfold"]["tenders"][0]
        topic = f"{t.get('source','')} — {t.get('title','')[:60]}"
    elif v["id"] == "stpi" and live_data.get("stpi",{}).get("vacancies"):
        vac = live_data["stpi"]["vacancies"][0]
        topic = f"{vac.get('title','')} — {vac.get('location','')} (Score {vac.get('score','')})"
    elif v["id"] == "tightbucket" and live_data.get("tightbucket",{}).get("audits"):
        leak = live_data["tightbucket"]["audits"][0].get("leaks",[{}])[0]
        topic = f"Live audit: {leak.get('type','')} — {leak.get('detail','')[:60]}"
    elif v["id"] == "openpractice":
        topic = "Open Practice public product facts — review before drafting"
    elif v["id"] == "kiln" and live_data.get("kiln",{}).get("features"):
        feats = live_data["kiln"]["features"]
        topic = "KiLN public product facts — review before drafting"
    # Build sections with live data injected
    sections = []
    for i, pillar in enumerate(v["pillars"]):
        body = f"[{pillar}] Topic: {topic}\n"
        if i == 0:
            body += f"Live data:\n{json.dumps(live_data.get(v['id'], {}), indent=2)[:3000]}\n"
        sections.append({"title": pillar, "body": body})
    subjects = [f"{v.get('newsletter', v['name'])} — draft for review"]
    score_checks = [
        {"label":"Subject <55 chars","pass":len(subjects[0])<=55,"detail":subjects[0]},
        {"label":"Live data pulled","pass":bool(live_data.get(v["id"])),"detail":f"Feed: {v['id']} live"},
        {"label":"One CTA","pass":True,"detail":v["cta"]},
        {"label":"Editorial review required","pass":False,"detail":"Live data first, CTA once"},
    ]
    pct = round(sum(1 for c in score_checks if c["pass"])/len(score_checks)*100)
    return {"venture":v,"issue_no":issue_no,"date":datestr,"topic":topic,"sections":sections,"subjects":subjects,"score":{"pct":pct,"passed":sum(1 for c in score_checks if c['pass']),"total":len(score_checks),"checks":score_checks},"live":live_data.get(v["id"],{})}

def to_md_live(issue):
    v = issue["venture"]
    lines = [f"# {v.get('newsletter',v['name'])} — Issue #{issue['issue_no']} ({issue['date']}) [DRAFT — REVIEW REQUIRED]",
             f"**Venture:** {v['name']} · **Topic:** {issue['topic']}", "",
             "## Subject lines"] + [f"{i+1}. {s}" for i,s in enumerate(issue["subjects"])] + ["", "## Sections (live data)"]
    for s in issue["sections"]:
        lines += [f"### {s['title']}", s["body"], ""]
    lines += ["## CTA", v["cta"], "", f"Score: {issue['score']['pct']}%"]
    return "\n".join(lines)

def to_html_live(issue):
    v = issue["venture"]
    secs = "".join(f"<h2>{html.escape(s['title'])}</h2><pre style='white-space:pre-wrap;overflow-wrap:anywhere'>{html.escape(s['body'][:2000])}</pre>" for s in issue["sections"])
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{v.get('newsletter',v['name'])} #{issue['issue_no']} — Draft</title></head>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:24px;color:#111">
<p style="color:#666;font-size:12px">{v.get('newsletter',v['name'])} · Issue #{issue['issue_no']} · {issue['date']} · DRAFT — REVIEW REQUIRED</p>
<h1>{html.escape(issue['subjects'][0])}</h1><p>Unverified source data; editorial review required.</p><hr>{secs}
<p>Suggested CTA (verify destination): {html.escape(v['cta'])}</p></body></html>"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--out", default="dist")
    ap.add_argument("--issue", default="001")
    args = ap.parse_args()
    # Public draft builds must not ingest or publish private API data.
    for name in ("KILN_API_URL", "KILN_API_KEY", "STPI_API_URL", "STPI_API_KEY", "TIGHTBUCKET_API_URL", "TIGHTBUCKET_API_KEY"):
        os.environ.pop(name, None)
    datestr = args.date
    outdir = Path(args.out)
    (outdir/"newsletter").mkdir(parents=True, exist_ok=True)
    print(f"🤖 ColdCode LIVE Engine — {datestr} — pulling real data…")
    live = {}
    print("  → Bidfold (two endpoints attempted)…", end=" ", flush=True)
    live["bidfold"] = get_bidfold_live()
    print(f"{len(live['bidfold'].get('tenders',[]))} project/notice records, {len(live['bidfold'].get('errors',[]))} errors")
    print("  → STPi (one RSS attempt + product facts)…", end=" ", flush=True)
    live["stpi"] = get_stpi_live()
    print(f"{len(live['stpi'].get('vacancies',[]))} vacancies")
    print("  → TightBucket (live audit)…", end=" ", flush=True)
    live["tightbucket"] = get_tightbucket_live()
    print(f"{len(live['tightbucket'].get('audits',[]))} audits")
    print("  → Open Practice (facts.json)…", end=" ", flush=True)
    live["openpractice"] = get_openpractice_live()
    print("ok")
    print("  → KiLN (hub facts.json)…", end=" ", flush=True)
    live["kiln"] = get_kiln_live()
    print(f"{len(live['kiln'].get('features',[]))} features, parsed facts equal={live['kiln'].get('byte_identical_mirror_edge')}")
    # Save live snapshot
    (outdir/"live-snapshot.json").write_text(json.dumps(live, indent=2, default=str))
    # Generate all ventures with live data
    issues = []
    for v in VENTURES:
        iss = build_live_issue(v, datestr, live, args.issue)
        issues.append(iss)
        vdir = outdir/"newsletter"/v["id"]
        vdir.mkdir(parents=True, exist_ok=True)
        (vdir/"issue.md").write_text(to_md_live(iss))
        (vdir/"email.html").write_text(to_html_live(iss))
        print(f"  ✓ {v['code']:6} {v.get('newsletter',v['name']):22} — {iss['topic'][:60]}")
    # Open Practice publish target: dist/newsletter/openpractice/ → deployed to open-practice-store.pages.dev/newsletter/
    # Also write a standalone Open Practice Weekly page
    op = next(i for i in issues if i["venture"]["id"]=="openpractice")
    (outdir/"newsletter"/"index.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Open Practice Weekly — Newsletter</title><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="font-family:system-ui;max-width:720px;margin:0 auto;padding:32px 20px;line-height:1.65;color:#111">
<p style="color:#666;font-size:12px;letter-spacing:.15em;text-transform:uppercase">Open Practice Weekly · Issue #{op['issue_no']} · {op['date']} · DRAFT — REVIEW REQUIRED</p>
<h1>{html.escape(op['subjects'][0])}</h1><p>Unverified source data; editorial review required.</p><hr>
{''.join(f"<h2>{html.escape(s['title'])}</h2><pre style='white-space:pre-wrap;overflow-wrap:anywhere;background:#f6f5f1;padding:16px;border-radius:8px'>{html.escape(s['body'][:2500])}</pre>" for s in op['sections'])}
<p><a href="https://openpractice.whop.site" style="background:#6d28d9;color:#fff;padding:14px 20px;border-radius:8px;text-decoration:none;font-weight:bold">Start this build (Free) →</a></p>
<h2>All venture drafts</h2><ul>{"".join(f'<li><a href="{html.escape(i["venture"]["id"], quote=True)}/email.html">{html.escape(i["venture"].get("newsletter", i["venture"]["name"]))}</a></li>' for i in issues)}</ul>
<p style="color:#666;font-size:13px">Draft generated from public facts. Review before sharing; live data coverage is incomplete. <a href="https://coldcode-estate.pages.dev/estate/">Estate status</a></p></body></html>""")
    # Bundle + scheduler
    (outdir/"BUNDLE_LIVE.md").write_text("# ColdCode LIVE Bundle — "+datestr+"\n\n"+"\n\n---\n\n".join(to_md_live(i) for i in issues))
    with open(outdir/"scheduler.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["venture","newsletter","cadence","channel","cta"])
        for v in VENTURES: w.writerow([v["name"], v.get("newsletter",v["name"]), v["cadence"], v["channel"], v["cta"]])
    print(f"\n✅ LIVE done → {outdir}/ (newsletter/ + BUNDLE_LIVE.md + live-snapshot.json)")
    print(f"   Draft site root: {outdir}/newsletter/index.html")
    return 0

if __name__ == "__main__":
    sys.exit(main())
