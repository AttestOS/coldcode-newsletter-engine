import unittest
from datetime import datetime, timezone
from recipient_selection import select

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
BASE = {"email": "user@example.test", "venture": "stpi", "observed_at": "2026-12-06T10:00:00Z", "evidence_ref": "private-provider-event:123"}
MANIFEST = {"venture": "stpi", "exported_at": "2026-12-07T10:00:00Z", "source": "private-export", "send_history_complete": True, "bounce_history_complete": True, "suppression_history_complete": True, "reply_history_complete": True}

def event(kind, **kwargs):
    return {**BASE, "kind": kind, **kwargs}

class SelectionTests(unittest.TestCase):
    def choose(self, records, manifests=None):
        return select(records, manifests if manifests is not None else [MANIFEST], now=NOW)

    def test_smtp_accepted_is_selected_without_requiring_newsletter_consent(self):
        rows, _ = self.choose([event('smtp_accepted')])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['send_status'], 'smtp_accepted')
        self.assertIn('not delivery confirmation', rows[0]['delivery_note'])

    def test_delivered_is_selected_but_unknown_or_no_send_is_not(self):
        self.assertEqual(len(self.choose([event('delivered')])[0]), 1)
        self.assertEqual(len(self.choose([])[0]), 0)
        with self.assertRaises(ValueError): self.choose([event('delivery_unknown')])

    def test_known_bounce_or_suppression_wins_even_after_later_send(self):
        for kind in ['bounce', 'undeliverable', 'unsubscribe', 'suppressed', 'complaint', 'reply_stop']:
            with self.subTest(kind=kind):
                self.assertEqual(self.choose([event('smtp_accepted'), event(kind, observed_at='2026-12-01T00:00:00Z')])[0], [])

    def test_suppression_from_another_venture_blocks_globally(self):
        other = {**MANIFEST, 'venture': 'bidfold'}
        self.assertEqual(self.choose([event('smtp_accepted'), event('unsubscribe', venture='bidfold')], [MANIFEST, other])[0], [])

    def test_each_venture_only_gets_its_own_sent_contacts(self):
        other = {**MANIFEST, 'venture': 'bidfold'}
        rows, _ = self.choose([event('smtp_accepted', venture='stpi')], [MANIFEST, other])
        self.assertEqual([r['venture'] for r in rows], ['stpi'])

    def test_duplicate_and_case_normalization(self):
        rows, report = self.choose([event('smtp_accepted'), event('smtp_accepted', email='USER@example.test')])
        self.assertEqual(len(rows), 1)
        self.assertEqual(report['eligible_total'], 1)
        self.assertNotIn('user@example.test', str(report))

    def test_incomplete_or_stale_or_future_export_fails_closed(self):
        for changes in [{'suppression_history_complete': False}, {'send_history_complete': False},
                        {'bounce_history_complete': False}, {'reply_history_complete': False},
                        {'exported_at':'2026-11-01T00:00:00Z'}, {'exported_at':'2026-12-08T00:00:00Z'}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.choose([event('smtp_accepted')], [{**MANIFEST, **changes}])

    def test_missing_evidence_unknown_status_and_future_event_fail_closed(self):
        for e in [event('smtp_accepted', evidence_ref=''), event('accepted'),
                  event('smtp_accepted', observed_at='2026-12-08T00:00:00Z'),
                  event('smtp_accepted', email='not-an-email')]:
            with self.subTest(kind=e['kind']), self.assertRaises(ValueError): self.choose([e])

    def test_other_venture_cannot_masquerade_as_own(self):
        with self.assertRaises(ValueError): self.choose([event('smtp_accepted', venture='unknown')])

class CommandTests(unittest.TestCase):
    def test_cli_creates_private_output_and_does_not_print_addresses(self):
        import json, os, subprocess, sys, tempfile
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        m = {**MANIFEST, 'exported_at': now}
        events = [{**event('smtp_accepted'), 'observed_at': now}]
        with tempfile.TemporaryDirectory() as d:
            events_path = os.path.join(d, 'events.jsonl')
            manifest_path = os.path.join(d, 'manifests.json')
            output_path = os.path.join(d, 'eligible.jsonl')
            with open(events_path, 'w') as f:
                for e in events: f.write(json.dumps(e) + '\n')
            with open(manifest_path, 'w') as f: json.dump([m], f)
            cmd = [sys.executable, 'recipient_selection.py', '--events', events_path, '--manifests', manifest_path, '--output', output_path]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertNotIn('user@example.test', result.stdout + result.stderr)
            self.assertEqual(os.stat(output_path).st_mode & 0o777, 0o600)
            with open(output_path) as f: self.assertEqual(json.loads(f.readline())['email'], 'user@example.test')
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)

if __name__ == '__main__': unittest.main()
