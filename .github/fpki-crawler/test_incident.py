"""Run with python -m unittest discover -s .github/fpki-crawler."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import incident

URL = 'http://crls.pki.state.gov/SIA/CertsIssuedByADRootCA.p7c'
ENV = {'GITHUB_SERVER_URL': 'https://github.com', 'GITHUB_REPOSITORY': 'test/site',
       'GITHUB_RUN_ID': '123'}
BOT_ISSUE = {'number': 7, 'user': {'login': incident.BOT}, 'body': incident.MARKER,
             'html_url': 'https://github.com/test/site/issues/7'}


class FailureTest(unittest.TestCase):
    def test_timeout(self):
        baseline = {'valid-certs': [{'subject': 'common_name:State AD Root CA,other:example',
                                     'sia-entries': {URL: ['A', 'B', 'B']}}]}
        reason = incident.download_failure({'kind': 'ConnectTimeout', 'url': URL}, baseline)
        self.assertIn('timed out', reason)
        self.assertIn('State AD Root CA', reason)
        self.assertIn('2 distinct', reason)
        self.assertIn(f']({URL})', reason)

    def test_no_untrusted_links_or_credentials(self):
        for url in ['https://new.example/path', 'https://user:secret@host/path',
                    'https://host/file?token=secret', 'http://host/evil)\n@team']:
            reason = incident.download_failure({'kind': 'HTTPError', 'url': url, 'status': 503}, {})
            self.assertIn('HTTP 503', reason)
            self.assertNotIn(url, reason)
            self.assertNotIn('@', reason)

    def test_failed_check_and_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(incident.describe(folder, None)[0], 'crawl')
            for key in ('problems', 'rerun_reasons'):
                (folder / 'summary.json').write_text(json.dumps({key: ['Missing CA\n@everyone']}))
                kind, reason = incident.describe(folder, None)
                self.assertEqual(kind, 'validation')
                self.assertIn('Missing CA', reason)
                self.assertNotIn('@', reason)

    def test_history_uses_last_failure_and_actual_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, last = Path(tmp, 'attempt-1'), Path(tmp, 'attempt-2')
            for attempt, time in [(first, '14:30 UTC'), (last, '14:55 UTC')]:
                attempt.mkdir()
                (attempt / 'started').write_text(time)
            (first / 'crawler-exit').write_text('124')
            (last / 'summary.json').write_text(json.dumps({'problems': ['Invalid bundle']}))
            kind, details = incident.summarize(last, None)
            self.assertEqual(kind, 'validation')
            self.assertTrue(details.startswith('- Invalid bundle'))
            self.assertIn('14:30 UTC — The crawler exceeded', details)
            self.assertIn('14:55 UTC — Invalid bundle', details)

    @patch.dict(os.environ, ENV, clear=True)
    def test_specific_remediation(self):
        for field, text in [('VERIFY', 'hashes'), ('PUBLISH', 'permissions')]:
            with patch.dict(os.environ, {field: 'failure', 'MAINTAINER': 'org/team'}):
                _, body = incident.report()
                self.assertIn(text, body)
                self.assertIn('@org/team', body)
        self.assertNotIn('@', incident.report()[1])


@patch.dict(os.environ, ENV, clear=True)
@patch('incident.api')
class LifecycleTest(unittest.TestCase):
    def test_create_without_touching_human_or_unrelated_issues(self, api):
        api.side_effect = [[dict(BOT_ISSUE, user={'login': 'human'}), dict(BOT_ISSUE, body='other'),
                            dict(BOT_ISSUE, pull_request={})], [], {}, BOT_ISSUE]
        incident.reconcile()
        self.assertEqual(api.call_args.args, ('issues',))
        self.assertEqual(api.call_args.kwargs['labels'], [incident.LABEL])
        self.assertTrue(api.call_args.kwargs['body'].startswith(incident.MARKER))

    def test_update(self, api):
        api.side_effect = [[BOT_ISSUE], {}]
        incident.reconcile()
        self.assertEqual(api.call_count, 2)
        self.assertEqual(api.call_args.args, ('issues/7',))
        self.assertEqual(api.call_args.kwargs['method'], 'PATCH')

    def test_recover(self, api):
        os.environ['PR_URL'] = 'https://github.com/test/site/pull/8'
        api.side_effect = [[BOT_ISSUE], {}, []]
        incident.reconcile()
        self.assertEqual(api.call_args.kwargs['state'], 'closed')
        self.assertIn(os.environ['PR_URL'], api.call_args.kwargs['body'])
        incident.reconcile()
        self.assertEqual(api.call_count, 3)
