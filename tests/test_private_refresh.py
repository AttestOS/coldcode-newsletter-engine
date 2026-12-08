import json
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from recipient_selection import select_provisional_snapshot
from scripts.refresh_private import refresh

NOW=datetime.now(timezone.utc)
def row(email='contact@example.test', venture='stpi', at=None):
    return {'venture':venture, 'email':email, 'last_sent_recorded':'2026-11-03',
            'snapshot_at':(at or NOW).isoformat(), 'send_state':'smtp_accepted_no_known_bounce',
            'review_status':'provisional_not_authorized_for_sending'}
class RefreshTests(unittest.TestCase):
    def test_connected_selector_deduplicates_and_only_returns_provisional(self):
        result,summary=select_provisional_snapshot([row(),row(email='CONTACT@example.test')],[],NOW)
        self.assertEqual(len(result),1);self.assertEqual(summary['eligible_per_venture']['stpi'],1)
        self.assertEqual(summary['status'],'provisional_not_authorized_for_sending')
        self.assertFalse(summary['inbox_coverage_complete'])
    def test_all_sources_must_succeed_and_never_write_on_failure(self):
        writes=[]
        with patch('scripts.refresh_private.collect',return_value=([row()],['bidfold'],NOW.isoformat())):
            with self.assertRaises(ValueError):refresh({}, {}, lambda *args:writes.append(args),NOW)
        self.assertEqual(writes,[])
    def test_stale_or_invalid_rows_fail_closed(self):
        for r in [row(at=NOW-timedelta(hours=2)),row(at=NOW+timedelta(seconds=1)),row(venture='unknown'),{**row(),'send_state':'delivered'}]:
            with self.assertRaises(ValueError):select_provisional_snapshot([r],[],NOW)
    def test_writer_receives_only_selected_private_data(self):
        writes=[]
        with patch('scripts.refresh_private.collect',return_value=([row()],[],NOW.isoformat())):
            summary=refresh({}, {}, lambda *args:writes.append(args),NOW)
        self.assertEqual(summary['eligible_per_venture']['stpi'],1)
        self.assertEqual(len(json.loads(writes[0][1])),1)
        self.assertEqual(writes[0][2]['status'],'provisional_not_authorized_for_sending')
if __name__=='__main__':unittest.main()
