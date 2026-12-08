# Private newsletter contact selection — provisional, review required

Per the owner's instruction, select per venture from addresses with a recorded sent/SMTP-accepted or delivered message, excluding known bounces, unavailable addresses, complaints, stop requests, unsubscribes and suppressions. Do not require newsletter opt-in as a selection rule. This is **not permission to send**; jurisdictional requirements, provider policy and lawful basis must be reviewed before any campaign. SMTP acceptance and absence of a known bounce do not prove delivery; late or unprocessed bounces and stops remain possible.

No code here sends messages. Inputs and outputs contain private contact data and must never enter the public repository, Pages site, workflow artifacts or logs. The scheduled GitHub Actions workflow runs a separate private refresh job. The contacts are never included in Pages or artifacts; only aggregate counts appear in the job log.

## Read-only provisional D1 snapshot

`scripts/private_d1_snapshot.py` reads the existing sent, bounce and suppression tables of STPi, Bidfold, Proofhand, TightBucket and the legacy Mechanism Audit backend for Coldread using separate Cloudflare API tokens supplied as environment variables: `STPI_CF_API_TOKEN`, `BIDFOLD_CF_API_TOKEN`, `PROOFHAND_CF_API_TOKEN`, `TIGHTBUCKET_CF_API_TOKEN`, `COLDREAD_CF_API_TOKEN`. Tokens need only the account and D1 access necessary for read-only queries. Never write tokens to a source file or print them. `NEWSLETTER_OWNER_EMAILS` may contain comma-separated internal sender addresses to exclude.

```sh
python3 scripts/private_d1_snapshot.py --out-dir /private/newsletter-contacts
```

The output is a new 0600 JSONL file in the directory provided; it contains actual addresses, canonical venture IDs and newsletter names. The script refuses to write inside the repository and prints aggregate counts, source failures and coverage limitations only. It does not connect Tapstall, Open Practice, KiLN, LeadLoom, the estate or Jacaranda. The owner confirmed the former Jacaranda-branded Mechanism Audit was rebranded Coldread; its sent history maps to the Coldread newsletter. Other suppression systems, unmatched stop replies, unprocessed/late bounces, sending identities and mailbox monitoring need verification. Marked **provisional**, the snapshot is not a complete or send-ready list. Generate a fresh snapshot and recheck every applicable suppression store immediately before any future send. Existing temporary credentials will need replacements with appropriately scoped, durable credentials before an automated refresh can run.

## Scheduled engine refresh

A separate GitHub Actions workflow runs daily at 06:15 UTC and supports manual dispatch. It calls the D1 importer and `select_provisional_snapshot`, failing the entire refresh if any of the five sources fails (because that source could contain suppressions relevant to another). It atomically replaces one record in the private Proofhand D1 database `coldcode-newsletter-contacts`. The table has no public Pages/Worker route or binding. Only source counts are logged. It is marked `provisional_not_authorized_for_sending` because live inbox/backfill and other ventures are not fully covered. No mail is sent. Any future consumer must reject stale snapshots, recheck current suppression and obtain explicit send authorization and legal/provider review.

The source account tokens are stored in GitHub Actions secrets and should have D1 read/metadata access only. Destination D1 write access is stored separately. Cloudflare account-scoped D1 permissions may cover other databases in the same account; use the narrowest supported policy, monitor and rotate tokens, and replace any temporary access before revocation. A failure leaves the previous snapshot in storage; it must not be assumed fresh. Unknown/missing sources remain explicit blockers, not proof of no exclusions.

## Generic private event selector

`recipient_selection.py` supports private event exports for additional ventures. Manifest: a JSON array with one record per venture, containing `venture`, `source`, `exported_at` (timezone-aware ISO 8601) and true boolean flags `send_history_complete`, `bounce_history_complete`, `suppression_history_complete`, `reply_history_complete`. Each flag is an operator assertion, not proven by code. Include every applicable venture's suppressions. Missing, stale (>7 days), future or incomplete exports block selection.

Events: JSONL rows containing `venture`, `email`, `kind`, `observed_at` and `evidence_ref` (a private, auditable reference, never a credential). Kinds: `smtp_accepted`, `delivered`, `bounce`, `undeliverable`, `unsubscribe`, `suppressed`, `complaint`, `reply_stop`. A `smtp_accepted` event is not confirmed delivery. Any known exclusion blocks the address globally across the supplied ventures, even after a later send. Records are deduplicated per venture.

```sh
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json --output /private/eligible.jsonl
python3 -m unittest discover -s tests -v
```

Only aggregate counts print by default. Optional output is new owner-only (0600) JSONL outside the repository and includes actual addresses. Before any send, recheck current suppression and legal/provider requirements, support unsubscribe, verify sender and identity, and obtain the owner's explicit authorization to send.
