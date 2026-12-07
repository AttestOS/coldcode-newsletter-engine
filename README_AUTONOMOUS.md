# ColdCode Newsletter Engine — AUTONOMOUS MODE

One system that generates a perfect, venture-specific issue for all nine ventures (+ Estate Dispatch) **autonomously** — no manual topic, no manual data entry.

## Two Ways to Run It

### 1. Web App (Live Preview — Port 8000)
Open the app → click **🤖 AUTONOMOUS — Generate All 9 + Estate** (or it auto-runs on load).
- Auto-picks topic + data per venture (seeded by date: same day = same issue)
- Generates all 10 issues, scores each, builds scheduler + bundle
- Dashboard grid: subject, CTA, next send, channel, quality %
- Download: Full Bundle (.md), Scheduler (.csv), per-venture .md/.html, WhatsApp, LinkedIn
- Click any card → Open Issue → full Email / Flipbook / WhatsApp / LinkedIn / Archive / Scorecard tabs

### 2. Python Engine (Cron / Server)
```bash
cd coldcode-newsletter-engine
python3 generate_newsletters.py --date 2026-12-14
# or: python3 generate_newsletters.py  (defaults to today)
```
Outputs to `generated/<date>/`:
```
generated/2026-12-14/
  BUNDLE.md          — all 10 issues combined (819 lines)
  scheduler.csv      — next send per venture
  dashboard.md       — pipeline health table
  estate/  stpi/  tapstall/  bidfold/  proofhand/
  tightbucket/  coldread/  openpractice/  kiln/  leadloom/
    issue.md         — full issue
    email.html       — 600px mobile email
    whatsapp.txt     — WhatsApp teaser
    linkedin.txt     — LinkedIn insight post
    flipbook.json    — 8-page plan + hotspots
    archive.md       — HTML archive URL/meta/schema
    score.json       — quality scorecard
```

## Autonomous Logic (Same in Both)
1. **Date-seeded feeds:** Each venture has a feed function (Bidfold tenders, STPi vacancies, TightBucket leaks, etc.) seeded by date + venture ID. Same day = same issue; next day = fresh data. Swap feed functions for live APIs when ready.
2. **Fixed format:** 3 sections, 80/20 reader-serving, one CTA, 5-7 min read, forwardable.
3. **Auto-scorecard:** Subject length, promise, CTA, segmentation, flipbook+archive, original data. Fix any `!` before sending.
4. **Auto-scheduler:** Next send from cadence (Weekly Tue for Tapstall, Weekly for STPi/Bidfold/TightBucket/Open Practice, Bi-weekly for Proofhand/Coldread/LeadLoom, Monthly for Estate/KiLN).
5. **Auto-package:** Flipbook plan (8 pages + hotspots), HTML archive brief, WhatsApp + LinkedIn variants.

## Latest Run — 2026-12-14
| Venture | Newsletter | Topic | Score | Next Send |
|---|---|---|---|---|
| MASTER Estate Dispatch | Estate Dispatch | The defect we published and fixed | 88% | 2027-01-13 |
| 01 STPi | The Placement Desk | Finance roles in Harare — unindexed posts | 100% | 2026-12-21 |
| 02 Tapstall | Tapstall Tuesday | WhatsApp price-ask lost order | 75% | 2026-12-15 |
| 03 Bidfold | The Tender Desk | UNDP solar tenders in ZW | 88% | 2026-12-21 |
| 04 Proofhand | Proof of Work | CAPTCHA friction tax with numbers | 88% | 2026-12-21 |
| 05 TightBucket | The Leak List | Trial stalls at the form | 88% | 2026-12-21 |
| 06 Coldread | The Promise Trace | 'Secure checkout' — keep/repair/rebuild | 75% | 2026-12-21 |
| 07 Open Practice | Open Practice Weekly | AI from Zero — Activity 12 | 88% | 2026-12-21 |
| 08 KiLN | The Hub Ledger | Cohort evidence in one DB | 88% | 2027-01-13 |
| 09 LeadLoom | The Consent Queue | Phone validation defect (dry-run) | 75% | 2026-12-21 |

## Cron Example (Daily Autonomous Generation)
```bash
# crontab: 0 6 * * * cd /home/user/coldcode-newsletter-engine && python3 generate_newsletters.py >> engine.log 2>&1
```

## Files
- `index.html` — Web app (single-issue + autonomous, self-contained)
- `generate_newsletters.py` — Python autonomous engine
- `generated/<date>/` — Output bundle per run
