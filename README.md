# ColdCode Newsletter Engine — Live (KiLN)

Autonomous newsletter engine for ColdCode SI Labs. Pulls **live data** each morning
(Bidfold 13 tender sources, STPi 121 endpoints, TightBucket live audit, KiLN hub facts,
Open Practice facts) and generates venture-specific issues for all nine ventures + Estate.

**Runs on:** GitHub Actions (daily 06:00 UTC) → Cloudflare Pages (NEW project `coldcode-newsletter` on KiLN account)

**Live hosts:**
- KiLN Edge: https://kiln.coldcode-si-labs.workers.dev/ (canonical)
- KiLN Mirror: https://kiln-store-aq9.pages.dev/
- Estate: https://coldcode-estate.pages.dev/estate/
- Open Practice: https://open-practice-store.pages.dev/

**Run locally:**
```bash
python3 -m live.engine_live --out dist
```

**Temp creds (GitHub Secrets, 7-day TTL, revoke after push):**
- `CF_API_TOKEN` — Workers Scripts:Edit + Pages:Edit ONLY (KiLN account)
- `CF_ACCOUNT_ID_KILN` — KiLN Cloudflare account ID (vault cf-kiln)
- `GH_TOKEN` — fine-grained PAT, per-repo
- Optional: `KILN_API_URL/KEY`, `STPI_API_URL/KEY`, `TIGHTBUCKET_API_URL/KEY`

See `README_LIVE.md` for full push + rotation checklist (portfolio Appendix A).
