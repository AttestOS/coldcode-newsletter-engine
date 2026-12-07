# Newsletter recipient selection — proposed, offline only

This is **not connected to the venture pipelines, does not send email, and does not authorize a send**. Use only private exports from systems the owner is authorized to access. `sent`, SMTP acceptance, or an address that has not visibly bounced is not proof of final delivery or newsletter consent. Do not use a cold-prospect list as a subscription list.

## Input contract

The manifest is a private JSON array, one object per venture. Every venture whose suppression events could affect this selection must be included. Each has `venture`, `source` (an internal export reference), `exported_at` (timezone-aware ISO 8601) and three **boolean true** flags: `delivery_history_complete`, `consent_history_complete`, and `suppression_history_complete`. Flags are assertions by the export owner, not something the selector can verify. Exports older than seven days or timestamped in the future fail closed. Without a complete and fresh export covering all applicable suppression systems, do not use the results.

The events file is private JSONL, one event per line, containing `venture`, `email`, `kind`, `observed_at`, `evidence_ref` (a private, auditable reference; no secrets), and for `newsletter_consent` the exact `purpose` value `newsletter`. Supported kinds are `delivered`, `newsletter_consent`, `bounce`, `unsubscribe`, `suppressed`, `complaint`, and `reply_stop`. Only a provider-confirmed delivery event should be represented as `delivered`. Every consent must specifically permit that venture's newsletter; permission for a transactional message, cold sales outreach or another venture is not enough. Missing evidence, malformed timestamps, unsupported event types, or events newer than their export stop the run.

The selector requires both delivery and venture-specific newsletter consent. It deduplicates by venture and address and globally excludes any address with any known bounce, complaint, stop, unsubscribe, or suppression in the supplied histories, even if recorded by a different included venture. It does not infer absent suppression history, expiry, consent text, jurisdiction, or lawful basis. This is a conservative prefilter, not legal advice or a delivery system. A responsible operator must check current suppressions again immediately before any future send, reconcile live consent and applicable rules, use a functioning unsubscribe process, and obtain explicit send authorization.

## Run privately

```sh
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json --output /private/eligible.jsonl
python3 -m unittest discover -s tests -v
```

The first command prints aggregate counts only. The optional output is created with mode 0600, must not already exist, and cannot be inside this repository. It contains actual addresses and evidence references: protect it, set an appropriate retention period, never put it in a PR, public artifact, workflow log or Cloudflare Pages output, and delete it securely when no longer needed. Do not attach private data to the draft newsletter workflow. No event exports have been supplied or evaluated in this repository.
