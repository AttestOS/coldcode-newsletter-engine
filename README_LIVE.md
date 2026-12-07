# Newsletter draft engine — Proofhand deployment

The repository is `AttestOS/coldcode-newsletter-engine` and the separate Cloudflare Pages project `coldcode-newsletter` is on the Proofhand account, not KiLN. KiLN public facts are read as one feed; no KiLN account deployment is configured. This is a draft prototype, not an automated delivery system; no emails are sent.

## Coverage and limitations

- Bidfold attempts two endpoints: World Bank projects and UK Find a Tender; a World Bank project is **not** necessarily a procurement notice. UK endpoint may fail. The 13 listed sources are not all integrated.
- STPi tries a public RSS feed and public product facts; the 121 private endpoints are **not** connected. If no vacancies are available, none are invented.
- TightBucket uses basic HTTP/HTML heuristics on two public sites, not a mobile browser, checkout test, or spam test. Results are indicative only.
- KiLN and Open Practice read public facts. Other ventures do not yet have live feeds. Drafts contain source data and require human editing and verification.
- The generator disables private API credentials for this public deployment. Never publish private or customer data without explicit approval and safeguards.

## Operation

GitHub Actions runs at 06:00 UTC daily and supports manual dispatch. It generates drafts and uploads a workflow artifact, then deploys `dist/newsletter` to the root of `https://coldcode-newsletter.pages.dev/`. Pages and email drafts are public. Schedules may be delayed by GitHub and require Actions to be enabled.

Actions requires repository secrets `CLOUDFLARE_API_TOKEN` (Pages edit scoped to the Proofhand account) and `CLOUDFLARE_ACCOUNT_ID`. GitHub's built-in token is sufficient for checkout; no GitHub PAT is needed for daily operation. Replace the temporary Cloudflare token with a durable least-privilege deployment token **before** revoking it, or future deployments will fail. If you prefer, revoke immediately and leave scheduled publication disabled until a replacement is added. Rotate the uploaded spreadsheet credentials as planned.

To run locally: `python3 -m live.engine_live --out dist`. Output is draft material, not verified newsletters.
