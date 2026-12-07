import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('private_snapshot', Path(__file__).parent.parent / 'scripts/private_d1_snapshot.py')
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)

class PrivateSnapshotTests(unittest.TestCase):
    def test_private_import_maps_ventures_and_excludes_cross_venture_stop(self):
        def fake_api(path, token, sql=None):
            if path.startswith('/accounts?'):
                return [{'id': token}]
            if '/d1/database?' in path:
                db = {'t-stpi':'stpi-leads','t-bid':'deskos','t-proof':'attestos','t-tight':'tightbucket','t-mecha':'jacaranda-labs'}[token]
                return [{'name': db, 'uuid': db}]
            raise AssertionError('unexpected call')
        def fake_query(path, token, sql):
            if 'AS last_sent' in sql:
                return [{'email': 'kept@example.test', 'last_sent': '2026-12-07 01:00:00'},
                        {'email': 'stop@example.test', 'last_sent': '2026-12-07 01:00:00'}]
            return [{'value': 'stop@example.test'}] if token == 't-bid' and 'mail_suppress' in sql else []
        env = {'STPI_CF_API_TOKEN':'t-stpi', 'BIDFOLD_CF_API_TOKEN':'t-bid',
               'PROOFHAND_CF_API_TOKEN':'t-proof', 'TIGHTBUCKET_CF_API_TOKEN':'t-tight', 'COLDREAD_CF_API_TOKEN':'t-mecha'}
        # The script deliberately excludes .test addresses; use .example.org for these fixtures.
        def non_test_query(path, token, sql):
            return [{k: (v.replace('example.test', 'sample.example.org') if isinstance(v,str) else v) for k,v in row.items()}
                    for row in fake_query(path, token, sql)]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, env, clear=True), \
             patch.object(snapshot, 'api', fake_api), patch.object(snapshot, 'query', non_test_query), \
             patch.object(sys, 'argv', ['private_d1_snapshot.py', '--out-dir', tmp]):
            output = io.StringIO()
            with contextlib.redirect_stdout(output): snapshot.main()
            summary = json.loads(output.getvalue())
            self.assertNotIn('kept@', output.getvalue())
            self.assertNotIn('stop@', output.getvalue())
            self.assertEqual(summary['counts_by_venture'], {'stpi':1,'bidfold':1,'proofhand':1,'tightbucket':1,'coldread':1})
            path = Path(summary['snapshot_path'])
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual({r['venture'] for r in rows}, {'stpi','bidfold','proofhand','tightbucket','coldread'})
            self.assertTrue(all(r['email'] == 'kept@sample.example.org' for r in rows))
            self.assertTrue(all(r['review_status'] == 'provisional_not_authorized_for_sending' for r in rows))

    def test_repository_output_is_blocked(self):
        with patch.object(sys, 'argv', ['private_d1_snapshot.py', '--out-dir', str(Path(snapshot.__file__).parent)]):
            with self.assertRaises(ValueError): snapshot.main()

if __name__ == '__main__': unittest.main()
