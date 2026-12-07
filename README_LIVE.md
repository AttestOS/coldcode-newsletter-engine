# ColdCode Live Newsletter Engine — GitHub + Cloudflare

**Status:** Live feeds built and tested locally (2026-12-14). Ready to push to Open Practice.
**Portfolio basis:** `portfolio-coldcode-2026-11-23.pdf` (credential-free edition, 10 pages)

## What Was Built

### Live Feeds (No Simulated Data)
| Venture | Live Source | How It Works | Creds Needed? |
|---|---|---|---|
| **Bidfold** (13 sources) | World Bank API (live, no key) + UK Find a Tender + facts.json | `live/feeds/bidfold.py` — pulls real tenders each morning, caches last-good, falls back to facts | No (public APIs) |
| **STPi** (121 endpoints) | STPi facts.json + public RSS; private API if env set | `live/feeds/stpi.py` — `STPI_API_URL`/`STPI_API_KEY` env (temp creds) first, public fallback | Optional — private API only |
| **TightBucket** (live audit) | Real URL fetch + leak checks | `live/feeds/tightbucket.py` — measures load ms, hidden shipping, long forms on live URL | No (public audit); private API optional |
| **Open Practice** | facts.json (authoritative) + live site | `live/feeds/openpractice.py` — 20 paths, 250 activities, 39 tools from facts.json | No |
| **Estate** | coldcode-estate facts.json | Estate Dispatch scoreboard from live facts | No |

Test run 2026-12-14: Bidfold 5 real World Bank tenders, TightBucket 2 live audits (71ms), Open Practice facts live, STPi facts fallback (Indeed RSS 403 — handled gracefully).

### Orchestrator
`live/engine_live.py` — pulls all feeds, generates 10 venture issues with live data, validates, writes to `dist/`:
```
dist/
  newsletter/index.html          ← Open Practice Weekly (publish target)
  newsletter/<venture>/issue.md + email.html
  BUNDLE_LIVE.md
  live-snapshot.json             ← raw live data (audit trail)
  scheduler.csv
  cache/                         ← last-good feeds
```

### GitHub + Cloudflare Pipeline
- `.github/workflows/newsletter-engine.yml` — Daily 06:00 UTC cron + manual dispatch. Generates → validates → uploads artifact → deploys to Cloudflare Pages → commits bundle back.
- `wrangler.toml` — Pages project `open-practice-store`, output `dist/newsletter`, publishes to `/newsletter/` on `open-practice-store.pages.dev`
- Invariant (from portfolio Appendix D): **Nothing edited in production; generated and shipped.** Engine reads live estate, never writes to it except via Pages deploy.

## Temp Creds — Secure Handling (Read This First)

**Your portfolio (Appendix A) says:** Previous edition printed every token in full. Those values are unchanged by editing them out — they belong in a password manager and a rotation log. **Credential exposure is OPEN — rotate them.**

**Do NOT paste tokens in chat, email, or repo.** Use this secure path:

### 1. Mint scoped temp tokens (15 min)
**Cloudflare (KiLN account (vault cf-kiln — ID not in 2026-11-23 portfolio, KiLN is newer; get from Cloudflare dashboard)):**
- Dashboard → My Profile → API Tokens → Create Token → Custom
- Permissions: **Account → Workers Scripts: Edit** + **Account → Pages: Edit** ONLY. Nothing else.
- Account Resources: Include → KiLN account only
- TTL: 7 days (temp). Copy once.

**GitHub (Open Practice):**
- Your portfolio says Open Practice GitHub token is **dead (401)** and **API cannot create a PAT — must mint by human**. Mint a fine-grained PAT:
- Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate
- Repo access: Only `open-practice` repo (or engine repo). Permissions: Contents: Read+Write, Actions: Read+Write. Expiration: 7 days.

### 2. Add as GitHub Secrets (never in repo)
Repo → Settings → Secrets and variables → Actions → New repository secret:
- `CF_API_TOKEN` = Cloudflare temp token
- `CF_ACCOUNT_ID_KILN` = `3f249963e1d0ab789117f242cd85f175`
- `GH_TOKEN` = GitHub fine-grained PAT
- `STPI_API_URL` / `STPI_API_KEY` (optional, if STPi private API exists)
- `TIGHTBUCKET_API_URL` / `TIGHTBUCKET_API_KEY` (optional)

### 3. Push engine to GitHub
```bash
cd coldcode-newsletter-engine
git init && git add . && git commit -m "ColdCode Live Newsletter Engine"
git remote add origin https://github.com/<org>/coldcode-newsletter-engine.git
git push -u origin main
# Then: Actions → Newsletter Engine → Run workflow
```

### 4. Verify on Cloudflare
After workflow runs: `https://coldcode-newsletter.pages.dev/newsletter/` should show Open Practice Weekly Issue #001 (LIVE).
Edge worker `openpractice.open-practice.workers.dev` serves same directory (mirror + edge byte-identical per portfolio).

### 5. Revoke temp creds when done (portfolio rotation checklist)
1. Cloudflare: revoke temp token, mint scoped replacement in vault `cf-open-practice`
2. GitHub: revoke fine-grained PAT
3. Whop/Discord/Social: rotate per Appendix A checklist (in order: CF → GitHub → Whop → Discord → Social → Nostr)

## Open Practice Pipeline Connection
- **Mirror:** `open-practice-store.pages.dev` (Pages) — engine deploys here
- **Edge:** `openpractice.open-practice.workers.dev` (Worker) — serves identical directory
- **Storefront:** `openpractice.whop.site` (Whop) — checkout links from facts.json (authoritative, generated from billing table)
- **Facts:** `facts.json` (authoritative JSON, byte-identical mirror+edge) — engine reads it, never writes it
- **Newsletter path:** `/newsletter/` — new section, generated daily, no account, offline-friendly (matches Open Practice promise: free, no signup, work you keep)

## What Still Needs Human Action (Cannot Be Automated)
- Mint GitHub PAT (API cannot create PAT — portfolio Appendix B)
- Mint Cloudflare token (dashboard only for some actions; workers.dev rename needs Global API Key/dashboard)
- Buy root domain (portfolio #7 — highest-value infra action, money)
- Fix blog post-by-email typo domain (extra `g`, drops mail — portfolio Appendix C)

## Files
- `live/feeds/*.py` — Live adapters (Bidfold, STPi, TightBucket, Open Practice)
- `live/engine_live.py` — Orchestrator
- `.github/workflows/newsletter-engine.yml` — GitHub Actions (daily cron)
- `wrangler.toml` — Cloudflare Pages config
- `dist/` — Generated output (gitignored cache, committed bundle)
- `generate_newsletters.py` — Autonomous (simulated) engine — kept for offline use
- `index.html` — Web UI (single + autonomous)
