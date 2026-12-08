#!/usr/bin/env python3
"""Read-only, private snapshot of recorded SMTP sends and known suppressions.

No sending or remote writes. Output is provisional: mailbox ingest coverage and
other ventures' suppression stores have not been fully verified. Never use the
snapshot for a campaign without rechecking current logs and applicable rules.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = 'https://api.cloudflare.com/client/v4'
EMAIL = re.compile(r'^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+$')
DOMAIN = re.compile(r'^[a-z0-9.-]+\.[a-z]{2,}$')
VENTURE_IDS = {'stpi': 'stpi', 'deskos': 'bidfold', 'attestos': 'proofhand', 'tightbucket': 'tightbucket', 'mecha': 'coldread'}
NEWSLETTERS = {'stpi': 'The Placement Desk', 'deskos': 'The Tender Desk',
               'attestos': 'Proof of Work', 'tightbucket': 'The Leak List', 'mecha': 'The Promise Trace'}
# Owner confirmed the legacy Jacaranda-branded Mechanism Audit was rebranded Coldread.
# Every query only reads metadata, sent-mail records or suppression state.
SOURCES = {
 'stpi': ('stpi-leads',
   "SELECT lower(trim(email)) AS email, MAX(sent_at) AS last_sent FROM outreach WHERE status='sent' AND email IS NOT NULL AND sent_at IS NOT NULL GROUP BY lower(trim(email)) ORDER BY email",
   ["SELECT lower(trim(value)) AS value FROM dnc WHERE value IS NOT NULL",
    "SELECT lower(trim(email)) AS value FROM outreach WHERE email IS NOT NULL AND (status='bounced' OR reply_kind IN ('bounce','stop','undeliverable'))",
    "SELECT lower(trim(email)) AS value FROM leads WHERE email IS NOT NULL AND status IN ('dnc','dead','paused')"]),
 'deskos': ('deskos',
   "SELECT lower(trim(to_email)) AS email, MAX(sent_at) AS last_sent FROM outbox WHERE status='sent' AND sent_at IS NOT NULL GROUP BY lower(trim(to_email)) ORDER BY email",
   ["SELECT lower(trim(email)) AS value FROM mail_suppress WHERE email IS NOT NULL",
    "SELECT lower(trim(entry)) AS value FROM dnc WHERE entry IS NOT NULL",
    "SELECT lower(trim(email)) AS value FROM leads WHERE email IS NOT NULL AND status IN ('dnc','bounced','undeliverable')"]),
 'attestos': ('attestos',
   "SELECT lower(trim(to_email)) AS email, MAX(sent_at) AS last_sent FROM outbox WHERE status='sent' AND sent_at IS NOT NULL GROUP BY lower(trim(to_email)) ORDER BY email",
   ["SELECT lower(trim(email)) AS value FROM suppress WHERE email IS NOT NULL",
    "SELECT lower(trim(contact_email)) AS value FROM prospects WHERE contact_email IS NOT NULL AND status IN ('unsub','bounced','undeliverable')"]),
 'mecha': ('jacaranda-labs',
   "SELECT lower(trim(to_email)) AS email, MAX(sent_at) AS last_sent FROM outbox WHERE status='sent' AND sent_at IS NOT NULL GROUP BY lower(trim(to_email)) ORDER BY email",
   ["SELECT lower(trim(target)) AS value FROM suppress WHERE target IS NOT NULL",
    "SELECT lower(trim(email)) AS value FROM leads WHERE email IS NOT NULL AND status IN ('unsubscribed','bounced','undeliverable','blocked')"]),
 'tightbucket': ('tightbucket',
   "SELECT lower(trim(to_email)) AS email, MAX(sent_at) AS last_sent FROM outbox WHERE status='sent' AND sent_at IS NOT NULL GROUP BY lower(trim(to_email)) ORDER BY email",
   ["SELECT lower(trim(email)) AS value FROM optouts WHERE email IS NOT NULL",
    "SELECT lower(trim(to_email)) AS value FROM outbox WHERE to_email IS NOT NULL AND status='failed' AND (lower(error) LIKE '%bounced%' OR lower(error) LIKE '%undeliverable%')"]),
}

def api(path, token, sql=None):
    body = json.dumps({'sql': sql}).encode() if sql else None
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'private-estate-mail-audit', 'Content-Type': 'application/json'}
    request = urllib.request.Request(API + path, data=body, headers=headers, method='POST' if sql else 'GET')
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not result.get('success'):
        raise RuntimeError('API error')
    return result.get('result', [])

def query(path, token, sql):
    rows = []
    for offset in range(0, 100000, 250):
        pages = api(path, token, f'{sql} LIMIT 250 OFFSET {offset}')
        if not pages or any(not isinstance(p, dict) or not p.get('success', False) or not isinstance(p.get('results'), list) for p in pages):
            raise RuntimeError('query failed')
        part = [row for p in pages for row in p.get('results', [])]
        rows.extend(part)
        if len(part) < 250:
            return rows
    raise RuntimeError('data exceeds safety limit')

def collect(tokens, source_map=None):
    """Return in-memory private rows and coverage state; never log individual contacts."""
    owner_mail = {x.strip().lower() for x in os.environ.get('NEWSLETTER_OWNER_EMAILS', '').split(',') if EMAIL.fullmatch(x.strip())}
    blocked, blocked_domains, candidates, failures = set(owner_mail), set(), {}, []
    for col, (dbname, sent_sql, block_sqls) in SOURCES.items():
        try:
            token = tokens[col]
            if not token: raise RuntimeError('token not set')
            explicit = source_map.get(col) if source_map else None
            if explicit:
                matches = [(explicit['account_id'], explicit['database_id'])]
            else:
                accounts = api('/accounts?per_page=100', token)
                matches = []
                for account in accounts:
                    dbs = api('/accounts/' + account['id'] + '/d1/database?per_page=100', token)
                    matches.extend((account['id'], d['uuid']) for d in dbs if d['name'] == dbname)
            if len(matches) != 1:
                raise RuntimeError('database missing or ambiguous')
            account_id, db_id = matches[0]
            path = '/accounts/' + account_id + '/d1/database/' + db_id + '/query'
            for sql in block_sqls:
                for item in query(path, token, sql + " ORDER BY value"):
                    value = str(item.get('value') or '').strip().lower().removeprefix('@')
                    if EMAIL.fullmatch(value): blocked.add(value)
                    elif DOMAIN.fullmatch(value): blocked_domains.add(value)
            candidates[col] = query(path, token, sent_sql)
        except (KeyError, OSError, RuntimeError, ValueError, urllib.error.URLError):
            failures.append(col)
            candidates.pop(col, None)
    at = datetime.now(timezone.utc).isoformat()
    rows = []
    for col, records in candidates.items():
        for record in records:
            address = str(record.get('email') or '').strip().lower()
            if not EMAIL.fullmatch(address): continue
            domain = address.rsplit('@', 1)[1]
            if address in blocked or any(domain == d or domain.endswith('.' + d) for d in blocked_domains) or domain.endswith(('.test', '.invalid', '.example')) or domain in {'example.com', 'example.org', 'example.net'}:
                continue
            rows.append({'venture': VENTURE_IDS[col], 'newsletter': NEWSLETTERS[col], 'email': address,
                         'source': 'existing venture sent-mail ledger', 'send_state': 'smtp_accepted_no_known_bounce',
                         'last_sent_recorded': record.get('last_sent'), 'snapshot_at': at,
                         'review_status': 'provisional_not_authorized_for_sending'})
    return rows, [VENTURE_IDS[v] for v in failures], at


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', required=True, help='Private directory outside this repository')
    args = parser.parse_args()
    directory = Path(args.out_dir).resolve()
    repo = Path(__file__).resolve().parent.parent
    if directory.is_relative_to(repo):
        raise ValueError('private outputs must be outside repository')
    env_names = {'stpi': 'STPI_CF_API_TOKEN', 'deskos': 'BIDFOLD_CF_API_TOKEN',
                 'attestos': 'PROOFHAND_CF_API_TOKEN', 'tightbucket': 'TIGHTBUCKET_CF_API_TOKEN',
                 'mecha': 'COLDREAD_CF_API_TOKEN'}
    tokens = {key: os.environ.get(name, '').strip() for key, name in env_names.items()}
    rows, failures, at = collect(tokens)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
    filename = directory / ('snapshot-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '.jsonl')
    fd = os.open(filename, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        for row in rows: f.write(json.dumps(row, ensure_ascii=True) + '\n')
    print(json.dumps({'snapshot_path': str(filename), 'counts_by_venture': {VENTURE_IDS[v]: sum(r['venture'] == VENTURE_IDS[v] for r in rows) for v in SOURCES},
                      'unavailable_sources': failures,
                      'not_integrated': ['tapstall', 'openpractice', 'kiln', 'leadloom', 'estate', 'jacaranda'],
                      'warning': 'Provisional only: SMTP acceptance is not proof of delivery; unprocessed bounces, stops and inaccessible ventures are not covered. No messages sent.'}, indent=2))

if __name__ == '__main__':
    try: main()
    except Exception:
        print('Private snapshot failed. No contact details were printed.', file=sys.stderr)
        sys.exit(1)
