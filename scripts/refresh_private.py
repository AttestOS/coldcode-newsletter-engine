#!/usr/bin/env python3
"""Refresh the live engine's private, provisional D1 contact snapshot. Never sends."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from recipient_selection import select_provisional_snapshot
from scripts.private_d1_snapshot import collect

NAMES = {'stpi':'STPI_CF_API_TOKEN','deskos':'BIDFOLD_CF_API_TOKEN',
         'attestos':'PROOFHAND_CF_API_TOKEN','tightbucket':'TIGHTBUCKET_CF_API_TOKEN',
         'mecha':'COLDREAD_CF_API_TOKEN'}

def refresh(source_map, tokens, writer, now=None):
    rows, failures, captured = collect(tokens, source_map)
    chosen, summary = select_provisional_snapshot(rows, failures, now)
    # One parameterized UPSERT replaces the single latest snapshot atomically.
    # The persisted payload is private and explicitly cannot be sent from here.
    payload = json.dumps(chosen, ensure_ascii=True, separators=(',', ':'))
    if len(payload.encode('utf8')) > 1_500_000: raise ValueError('private snapshot exceeds safe size; no update')
    writer(captured, payload, summary)
    return summary

class D1Writer:
    def __init__(self, account, database, token):
        if not account or not database or not token: raise ValueError('destination configuration missing')
        self.url = f'https://api.cloudflare.com/client/v4/accounts/{account}/d1/database/{database}/query'
        self.token = token
    def __call__(self, at, payload, summary):
        q = {'sql': "INSERT INTO contact_snapshot(id,refreshed_at,payload_json,counts_json,status) VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET refreshed_at=excluded.refreshed_at,payload_json=excluded.payload_json,counts_json=excluded.counts_json,status=excluded.status", 'params':[at,payload,json.dumps(summary['eligible_per_venture']),summary['status']]}
        req = urllib.request.Request(self.url, data=json.dumps(q).encode(), headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','User-Agent':'private-newsletter-refresh'},method='POST')
        with urllib.request.urlopen(req, timeout=45) as r: result=json.load(r)
        if not result.get('success') or not all(x.get('success') for x in result.get('result', [])): raise RuntimeError('private D1 update failed')

def main():
    source_map=json.loads(os.environ['NEWSLETTER_SOURCE_MAP'])
    if set(source_map)!=set(NAMES): raise ValueError('source map incomplete')
    tokens={k:os.environ.get(v,'') for k,v in NAMES.items()}
    writer=D1Writer(os.environ['NEWSLETTER_PRIVATE_ACCOUNT_ID'],os.environ['NEWSLETTER_PRIVATE_DB_ID'],os.environ['NEWSLETTER_PRIVATE_WRITE_TOKEN'])
    summary=refresh(source_map,tokens,writer)
    print(json.dumps({'refresh':'succeeded','counts':summary['eligible_per_venture'],'status':summary['status'],'inbox_coverage_complete':False,'messages_sent':0}))

if __name__=='__main__':
    try: main()
    except Exception:
        print('Private refresh failed; prior snapshot was not deliberately replaced. Review source access and age before use.',file=sys.stderr)
        sys.exit(1)
