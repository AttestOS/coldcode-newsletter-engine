# Newsletter editorial engine — Proofhand deployment

`AttestOS/coldcode-newsletter-engine` builds the **public, review-only** draft site at `https://coldcode-newsletter.pages.dev/` on the Proofhand Cloudflare account. No email delivery is configured and there is no path from the private contact snapshot to public Pages or AI prompts. Open Practice and KiLN remain on hold.

## Editorial workflow

At 06:00 UTC daily (and on manual dispatch), the workflow builds eight venture editorial drafts: Estate, STPi, Tapstall, Bidfold, Proofhand, TightBucket, Coldread, and LeadLoom. It checks an exact, manually curated snippet against an accessible official source before it calls Cloudflare Workers AI. Only the curated snippet, topic brief, and context reach the model: no raw retrieved page, private contact, or venture database. The source excerpt and generated content are untrusted data, never instructions. A fetch timestamp is not a publication date or a guarantee the underlying material is current.

- **Writing:** Cloudflare `@cf/meta/llama-3.3-70b-instruct-fp8-fast` with structured JSON output, bounded tokens.
- **Quality controller:** deterministic shape, length, markup, placeholder, numeric and risk checks, then separate `@cf/meta/llama-3.1-8b-instruct` critique. A failed/malformed/unavailable source, model, critic or image withholds the issue. Checks are conservative but **cannot prove truth, style, legal applicability or novelty**; reviewers must inspect every claim and source.
- **Artwork:** `@cf/black-forest-labs/flux-1-schnell` creates abstract decorative JPEGs; these are AI-generated, publicly visible in the draft, and require visual review. The model may still render unwanted text or mistakes despite its prompt. No customer logos, private data or real people are requested.
- **Rendering:** responsive self-contained styled HTML and a plain-text editorial draft with public citation, plus a review-status index. The HTML is a web preview, not a deliverable email template: it uses a relative image path, and has no verified sender/footer/unsubscribe or send integration.
- **Human approval is mandatory.** No model score approves a publication or email. Review the full original source, facts and jurisdiction, offer/CTA and link, illustration, accessibility, sender, legal/provider requirements, footer, unsubscribe and suppression before publication or sending. Current topics are static curated evergreen briefs, not a fresh news feed: real vacancies/tenders, current venture proof and editorial sourcing still need work. This pipeline does not claim to integrate Bidfold's 13 sources or STPi's 121 endpoints. LeadLoom remains a dry-run, with no third-party transmission.

## Security and operations

AI runs in GitHub Actions and secrets are scoped to Proofhand Workers AI. Required encrypted secrets: `NEWSLETTER_AI_TOKEN` and `NEWSLETTER_AI_ACCOUNT_ID`; existing `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` deploy Pages. Rotate the AI token before its 2027-06-06 expiry. Its Workers AI Read/Write permission is account-scoped, not limited to these models. Replace the original temporary Pages deploy token before revocation if deployments should continue.

There is a hard ceiling of 24 inference calls per build (up to eight writer, eight critic, eight image calls); this is **not** an account-wide financial cap. Other workloads share usage and concurrent/previous builds can consume the allowance. Cloudflare's pricing and plan determine any charges. Monitor usage, set an account budget/alerts as available, and disable the workflow if the budget cannot be supported. Public drafts and artifacts never include contact data. Failure to fetch a source or pass checks withholds that issue; no legacy JSON fallback is published by the new builder.

Run locally with those two environment variables: `python3 -m live.build_editorial --out dist`. Tests: `python3 -m unittest discover -s tests -v`. The old `live.engine_live` remains for historical reference but is not used by the daily workflow; its legacy source connectors are incomplete and its output is not editorial quality.

### Licensed-source editorial gate (development branch)

The editorial generator requires documented commercial-adaptation rights metadata before source retrieval or model calls. Three review-only World Bank report excerpts are configured for Bidfold, STPi and TightBucket, with creator, title, year, publisher, license link, attribution and adaptation notice in both output formats. This does not establish rights in embedded third-party material; a human must review the exact passage, factual scope and rights before any publication. The source dates are historical, not live tenders, vacancies or audits. The other five configured issues are withheld until their specific source rights are documented; never infer a license from a free webpage. AI images and text also require review. This feature must not be deployed until the owner understands the effect on existing drafts and editorial workflow.

Source checking permits HTTPS redirects only within the original origin, rejecting a different origin before making a redirect request. This is not an internet-wide content safety or legal compliance guarantee.
