# Newsletter contact selection — proposed, offline only

Per the owner's instruction, select per venture from addresses with a recorded sent/SMTP-accepted or delivered message, excluding known bounces, unavailable addresses, complaints, stop requests, unsubscribes and suppressions. Do not require a newsletter opt-in as a selection rule. This is **not permission to send**; jurisdictional requirements, provider policy and lawful basis must be reviewed before any campaign. SMTP acceptance and absence of a known bounce do not prove delivery; late or unprocessed bounces and stops remain possible.

This prototype does not send mail and is not yet integrated with live pipeline exports. Inputs and outputs contain private contact data and must not enter the public repository, Pages site, artifact upload or logs.

## Private input format

Manifest: a JSON array with one record per venture, containing `venture`, `source`, `exported_at` (timezone-aware ISO 8601) and true boolean flags `send_history_complete`, `bounce_history_complete`, `suppression_history_complete`, `reply_history_complete`. Each flag is an assertion from an operator, not proven by the code. Include every applicable venture's suppressions, and recheck live lists immediately before a future send. Missing, stale (>7 days), future or incomplete exports block selection.

Events: JSONL rows containing `venture`, `email`, `kind`, `observed_at` and `evidence_ref` (a private, auditable reference, never a credential). Kinds: `smtp_accepted`, `delivered`, `bounce`, `undeliverable`, `unsubscribe`, `suppressed`, `complaint`, `reply_stop`. A `smtp_accepted` event represents a recorded successful SMTP acceptance, not confirmed delivery. Any known exclusion event blocks the address globally across the supplied ventures, even after a later send. Records are deduplicated per venture. This conservative cross-venture exclusion respects stop instructions but depends on complete exports.

```sh
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json
python3 recipient_selection.py --events /private/events.jsonl --manifests /private/manifests.json --output /private/eligible.jsonl
python3 -m unittest discover -s tests -v
```

Only aggregate counts print by default. Optional output is new owner-only (0600) JSONL outside this repository; it includes actual addresses and must remain private. No message is sent. Before any send, recheck current suppression and legal/provider requirements, support unsubscribe, verify sender and identity, and obtain the owner's explicit sending authorization.
