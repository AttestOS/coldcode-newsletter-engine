import unittest
from datetime import datetime, timezone
from recipient_selection import select

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
BASE = {"email": "user@example.test", "venture": "stpi", "observed_at": "2026-12-06T10:00:00Z", "evidence_ref": "private-provider-event:123"}
MANIFEST = {"venture": "stpi", "exported_at": "2026-12-07T10:00:00Z", "source": "private-export", "delivery_history_complete": True, "consent_history_complete": True, "suppression_history_complete": True}

def event(kind, **kwargs):
    return {**BASE, "kind": kind, **kwargs}

def eligible():
    return [event("delivered"), event("newsletter_consent", purpose="newsletter")]

class SelectionTests(unittest.TestCase):
    def choose(self, records, manifests=None):
        return select(records, manifests if manifests is not None else [MANIFEST], now=NOW)

    def test_delivery_and_venture_specific_newsletter_consent_are_required(self):
        self.assertEqual(len(self.choose(eligible())[0]), 1)
        self.assertEqual(len(self.choose([event('delivered')])[0]), 0)
        self.assertEqual(len(self.choose([event('newsletter_consent', purpose='newsletter')])[0]), 0)
        with self.assertRaises(ValueError): self.choose([event('newsletter_consent', purpose='sales')])

    def test_any_known_bounce_or_suppression_wins_even_after_later_delivery(self):
        for kind in ['bounce', 'unsubscribe', 'suppressed', 'complaint', 'reply_stop']:
            with self.subTest(kind=kind):
                self.assertEqual(self.choose(eligible() + [event(kind, observed_at='2026-12-01T00:00:00Z')])[0], [])

    def test_suppression_from_another_venture_blocks_globally(self):
        other = {**MANIFEST, 'venture': 'bidfold'}
        block = event('unsubscribe', venture='bidfold')
        self.assertEqual(self.choose(eligible() + [block], [MANIFEST, other])[0], [])

    def test_no_cross_venture_consent(self):
        other = {**MANIFEST, 'venture': 'bidfold'}
        records = [event('delivered', venture='stpi'), event('newsletter_consent', venture='bidfold', purpose='newsletter')]
        self.assertEqual(self.choose(records, [MANIFEST, other])[0], [])

    def test_duplicate_and_case_normalization(self):
        rows, report = self.choose(eligible() + [event('delivered', email='USER@example.test')])
        self.assertEqual(len(rows), 1)
        self.assertEqual(report['eligible_total'], 1)
        self.assertNotIn('user@example.test', str(report))

    def test_incomplete_or_stale_or_future_export_fails_closed(self):
        for changes in [{'suppression_history_complete': False}, {'consent_history_complete': False},
                        {'delivery_history_complete': False}, {'exported_at':'2026-11-01T00:00:00Z'},
                        {'exported_at':'2026-12-08T00:00:00Z'}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.choose(eligible(), [{**MANIFEST, **changes}])

    def test_missing_evidence_unknown_status_and_future_event_fail_closed(self):
        for e in [event('delivered', evidence_ref=''), event('accepted'),
                  event('delivered', observed_at='2026-12-08T00:00:00Z'),
                  event('delivered', email='not-an-email')]:
            with self.subTest(kind=e['kind']), self.assertRaises(ValueError): self.choose([e])

    def test_other_venture_cannot_masquerade_as_own(self):
        with self.assertRaises(ValueError): self.choose([event('delivered', venture='unknown')])


class CommandTests(unittest.TestCase):
    def test_cli_creates_private_output_and_does_not_print_addresses(self):
        import json, os, subprocess, sys, tempfile
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        m = {**MANIFEST, 'exported_at': now}
        events = [{**e, 'observed_at': now} for e in eligible()]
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
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)  # no overwrite

if __name__ == '__main__': unittest.main()
