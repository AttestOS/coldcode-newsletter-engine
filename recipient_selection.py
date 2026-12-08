#!/usr/bin/env python3
"""Private, offline, fail-closed newsletter recipient selection; does not send mail.

See RECIPIENTS.md for export format and privacy rules. This module is not connected
 to any live provider and must not be treated as a complete consent/suppression service.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

EMAIL = re.compile(r"^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+$")
KINDS = {"smtp_accepted", "delivered", "bounce", "undeliverable", "unsubscribe", "suppressed", "complaint", "reply_stop"}
STOP = {"bounce", "undeliverable", "unsubscribe", "suppressed", "complaint", "reply_stop"}


def timestamp(value: object) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("missing timestamp")
    try:
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid timestamp") from None
    if value.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return value.astimezone(timezone.utc)


def select(records: list[dict], manifests: list[dict], now: datetime | None = None,
           max_export_age_days: int = 7) -> tuple[list[dict], dict]:
    """Return private selected rows and aggregate counts, or fail on incomplete exports.

    Any known bounce or suppression for an address excludes it globally, even if
    followed by a later SMTP acceptance. Acceptance is not proof of delivery.
    The user requested selection based on sent mail, bounces and stop requests;
    separate permission and legal requirements must be reviewed before sending.
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or max_export_age_days < 0:
        raise ValueError("invalid clock or export freshness")
    now = now.astimezone(timezone.utc)
    enabled = {}
    for m in manifests:
        if not isinstance(m, dict):
            raise ValueError("invalid manifest")
        venture = m.get("venture")
        if not isinstance(venture, str) or not venture.strip() or venture in enabled:
            raise ValueError("venture manifest missing or duplicated")
        if not all(m.get(k) is True for k in ("send_history_complete", "bounce_history_complete", "suppression_history_complete", "reply_history_complete")):
            raise ValueError("incomplete history: selection blocked")
        as_of = timestamp(m.get("exported_at"))
        if as_of > now or now - as_of > timedelta(days=max_export_age_days):
            raise ValueError("future or stale export: selection blocked")
        if not isinstance(m.get("source"), str) or not m["source"].strip():
            raise ValueError("manifest source required")
        enabled[venture] = as_of
    if not enabled:
        raise ValueError("no venture manifests")

    seen = {}
    globally_blocked = set()
    for e in records:
        if not isinstance(e, dict):
            raise ValueError("invalid event")
        email, venture, kind = e.get("email"), e.get("venture"), e.get("kind")
        if not isinstance(email, str) or not EMAIL.fullmatch(email.strip()):
            raise ValueError("invalid event address")
        email = email.strip().lower()
        if venture not in enabled or kind not in KINDS:
            raise ValueError("unknown venture or event kind")
        occurred = timestamp(e.get("observed_at"))
        if occurred > now or occurred > enabled[venture]:
            raise ValueError("event timestamp after export or current time")
        if not isinstance(e.get("evidence_ref"), str) or not e["evidence_ref"].strip():
            raise ValueError("event evidence reference required")
        if kind in STOP:
            globally_blocked.add(email)
        else:
            key = (venture, email)
            row = seen.setdefault(key, {})
            if kind not in row or occurred > row[kind][0]:
                row[kind] = (occurred, e["evidence_ref"])

    chosen = []
    for (venture, email), row in sorted(seen.items()):
        if email in globally_blocked or not ("delivered" in row or "smtp_accepted" in row):
            continue
        kind = "delivered" if "delivered" in row else "smtp_accepted"
        chosen.append({"venture": venture, "email": email, "send_status": kind,
                       "last_observed_at": row[kind][0].isoformat(),
                       "evidence_ref": row[kind][1],
                       "delivery_note": "No recorded bounce; SMTP acceptance is not delivery confirmation"})
    counts = {venture: sum(r["venture"] == venture for r in chosen) for venture in enabled}
    return chosen, {"eligible_per_venture": counts, "eligible_total": len(chosen),
                    "note": "Preview only; no messages sent. Eligibility depends on complete, accurate exports and legal review."}


def select_provisional_snapshot(rows: list[dict], failures: list[str], now: datetime | None = None) -> tuple[list[dict], dict]:
    """Select the five-source private snapshot without claiming complete inbox coverage.

    Importer excludes known cross-source suppressions first; a failed source aborts
    the whole refresh because its suppression data could apply to other ventures.
    These rows must never be treated as campaign authorization.
    """
    if failures:
        raise ValueError("source unavailable: refresh blocked")
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ventures = {"stpi", "bidfold", "proofhand", "tightbucket", "coldread"}
    selected = {}
    for row in rows:
        if not isinstance(row, dict): raise ValueError("invalid snapshot row")
        v, email = row.get("venture"), row.get("email")
        if v not in ventures or not isinstance(email, str) or not EMAIL.fullmatch(email.strip()): raise ValueError("invalid snapshot row")
        if row.get("send_state") != "smtp_accepted_no_known_bounce" or row.get("review_status") != "provisional_not_authorized_for_sending": raise ValueError("unreviewed source state")
        at = timestamp(row.get("snapshot_at"))
        if at > now or now - at > timedelta(hours=1): raise ValueError("stale or future snapshot")
        if not row.get("last_sent_recorded"): raise ValueError("missing sent evidence")
        email = email.strip().lower()
        selected[(v,email)] = {"venture":v, "email":email, "last_sent_recorded":row["last_sent_recorded"]}
    result = [selected[k] for k in sorted(selected)]
    counts = {v: sum(x['venture']==v for x in result) for v in sorted(ventures)}
    return result, {"eligible_per_venture":counts, "status":"provisional_not_authorized_for_sending", "inbox_coverage_complete":False}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--events", required=True, help="Private JSONL event export")
    p.add_argument("--manifests", required=True, help="Private JSON manifest array")
    p.add_argument("--output", help="Optional new private JSONL; never commit, publish, or log it")
    args = p.parse_args()
    try:
        with open(args.events, encoding="utf-8") as f:
            records = [json.loads(line) for line in f if line.strip()]
        with open(args.manifests, encoding="utf-8") as f:
            manifests = json.load(f)
        if not isinstance(manifests, list):
            raise ValueError("manifest must be an array")
        chosen, summary = select(records, manifests)
        if args.output:
            path = Path(args.output)
            # Private recipient files must be outside this Git repository.
            repo = Path(__file__).resolve().parent
            if path.resolve().is_relative_to(repo):
                raise ValueError("private output inside repository blocked")
            # Never overwrite a file or follow an existing symlink; create owner-only.
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IRUSR | stat.S_IWUSR)
            try:
                with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
                    for row in chosen:
                        f.write(json.dumps(row, ensure_ascii=True) + "\n")
            except Exception:
                path.unlink(missing_ok=True)
                raise
        print(json.dumps(summary, indent=2))
    except (ValueError, OSError, json.JSONDecodeError):
        # Inputs may contain personal data; avoid echoing the offending line/path.
        p.exit(2, "Selection blocked: invalid, incomplete, stale, or inaccessible inputs. Check the private export.\n")


if __name__ == "__main__":
    main()
