"""Isolated checks for the optional Moodle profile. No Docker daemon needed."""

import csv
import gzip
import importlib.util
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import UUID

from infrastructure.keycloak.scripts.render_realm import assemble_realm
from scripts.verification.support import ENGINES, load_cases, load_sample_data
from scripts.verification.verify_moodle_sso import CALLBACK

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/decision-api'))


class MoodleProfileTests(unittest.TestCase):
    def test_client_and_pinned_subjects_are_opt_in(self):
        credentials = {'KEYCLOAK_LAB_USER_PASSWORD': 'fixture', 'KEYCLOAK_CLIENT_SECRET': 'fixture'}
        standalone = assemble_realm(credentials)
        self.assertNotIn('k6-moodle', {c['clientId'] for c in standalone['clients']})
        realm = assemble_realm(credentials, moodle_sso=True)
        client = next(c for c in realm['clients'] if c['clientId'] == 'k6-moodle')
        self.assertEqual([CALLBACK], client['redirectUris'])
        self.assertEqual('S256', client['attributes']['pkce.code.challenge.method'])
        self.assertFalse(client['directAccessGrantsEnabled'])
        self.assertFalse(client['implicitFlowEnabled'])
        self.assertEqual('moodle', realm['loginTheme'])
        self.assertFalse(any(c.get('directAccessGrantsEnabled') for c in realm['clients']))
        self.assertEqual(set(load_sample_data()['users']), {user['username'] for user in realm['users']})
        self.assertEqual(len(realm['users']), len({UUID(user['id']) for user in realm['users']}))

    def test_resolved_network_and_mounts(self):
        # Source the same command arrays and example files as the operator's config check.
        command = '''set -- config
source scripts/moodle-sso.sh
"${auth[@]}" config --format json
"${lms[@]}" config --format json'''
        output = subprocess.check_output(['bash', '-c', command], cwd=ROOT, text=True).strip()
        auth, end = json.JSONDecoder().raw_decode(output)
        lms = json.loads(output[end:])
        self.assertEqual(auth['networks']['authz_net']['name'], lms['networks']['authorization']['name'])
        self.assertEqual({'moodle'}, {n for n, s in lms['services'].items() if 'authorization' in s['networks']})
        for stack in (auth, lms):
            for service in stack['services'].values():
                for port in service.get('ports', []):
                    self.assertEqual('127.0.0.1', port['host_ip'])
        api = auth['services']['decision-api']['environment']
        web = lms['services']['moodle']['environment']
        self.assertEqual('false', api['LAB_SUBJECT_MODE'])
        self.assertEqual(web['K6_ISSUER'], api['K6_ISSUER'])
        self.assertNotIn('K6_ENGINE', web)
        self.assertEqual(web['MOODLE_URL'] + '/realms/k6-lab', web['K6_ISSUER'])
        for service in ('keycloak', 'cedar', 'opa'):
            self.assertFalse(auth['services'][service].get('ports'))
        self.assertEqual(auth['networks']['login']['name'], lms['networks']['login']['name'])
        self.assertTrue(auth['networks']['login']['internal'])
        self.assertIn('login', lms['services']['gateway']['networks'])
        self.assertIn('login', auth['services']['keycloak']['networks'])
        self.assertIn('backend', lms['services']['gateway']['networks'])
        self.assertIn('authz_net', auth['services']['keycloak']['networks'])
        self.assertEqual('k6-sso-auth_moodle_realm_v2', auth['volumes']['keycloak_pgdata']['name'])
        self.assertEqual(web['MOODLE_URL'] + '/auth/k6/callback.php', CALLBACK)
        source = auth['services']['keycloak']['volumes'][0]['source']
        self.assertTrue(source.endswith('/.runtime/sso/k6-lab-realm.json'))
        for service in ('init', 'moodle', 'cron'):
            mounts = {v['target']: v for v in lms['services'][service]['volumes']}
            plugin = mounts['/var/www/html/auth/k6']
            self.assertTrue(plugin['read_only'])
            self.assertTrue((Path(plugin['source']) / 'callback.php').is_file())
        mounts = {v['target']: v for v in lms['services']['moodle']['volumes']}
        self.assertEqual(ROOT / 'data/sample/data.json', Path(mounts['/opt/sample/data.json']['source']))
        self.assertTrue(mounts['/opt/k6-subjects.json']['read_only'])
        self.assertEqual(ROOT / 'data/moodle/subjects.json',
                         Path(mounts['/opt/k6-subjects.json']['source']))

    @unittest.skipUnless(shutil.which('php') or shutil.which('php8.3'), 'requires PHP CLI')
    def test_course_access_requires_three_matching_decisions(self):
        def reply(allowed):
            return dict(auth_mode='bearer_jwt', subject='sv_01', action='view', consistent=True,
                        resource={'type': 'course', 'id': 'LMS-ATTT01'},
                        results={name: dict(engine=name, status='ok', allow=allowed,
                                            decision='allow' if allowed else 'deny') for name in ENGINES})

        cases = [reply(True), reply(False)]
        for mutate in (
            lambda item: item.update(consistent=False),
            lambda item: item.update(subject='sv_huy'),
            lambda item: item['results'].pop('keycloak'),
            lambda item: item['results']['opa'].update(status='engine_error'),
            lambda item: item['results']['cedar'].update(allow=False, decision='deny'),
            lambda item: item['results']['keycloak'].update(allow='true'),
        ):
            invalid = reply(True)
            mutate(invalid)
            cases.append(invalid)
        code = r"""
        define('MOODLE_INTERNAL', true);
        require 'src/moodle/auth/k6/classes/course_access.php';
        foreach (json_decode(stream_get_contents(STDIN), true) as $reply) {
            echo \auth_k6\course_access::decision_status($reply, 'sv_01', 'view', 'LMS-ATTT01'), PHP_EOL;
        }
        """
        output = subprocess.check_output([shutil.which('php') or shutil.which('php8.3'), '-r', code],
                                         input=json.dumps(cases), cwd=ROOT, text=True)
        self.assertEqual(output.splitlines(), ['200', '403'] + ['503'] * 6)

    def test_moodle_comparisons_match_audit(self):
        evidence = ROOT / 'reports/evidence/moodle-compare-2026-12-12'
        checks = (evidence / 'http-checks.txt').read_text().splitlines()[1:-1]
        rows = [json.loads(row) for row in (evidence / 'decisions.jsonl').read_text().splitlines()]
        self.assertEqual(len(checks), 16)
        self.assertEqual(len({line.split()[-1] for line in checks}), 16)
        self.assertEqual(len(rows), 48)
        self.assertEqual(len({row['request_id'] for row in rows}), 48)
        for line in checks:
            user, course, action, expected, group = line.split()
            events = [row for row in rows if row['comparison_id'] == group]
            self.assertCountEqual([row['engine'] for row in events], ENGINES)
            for row in events:
                self.assertEqual((row['subject'], row['resource']['id'], row['action'], row['decision']),
                                 (user, course, action, expected))
                self.assertEqual(row['status'], 'ok')
                self.assertEqual(row['auth_mode'], 'bearer_jwt')
                self.assertFalse({'password', 'access_token', 'token', 'authorization'}.intersection(row))

    def test_retained_authenticated_runs_recalculate_from_http_samples(self):
        from app.audit import summarize_latencies

        evidence = ROOT / 'reports/evidence/moodle-sso-2026-12-12'
        users = load_sample_data()['users']
        expected = {case['id']: case['expected'] for case in load_cases() if case['subject'] in users}
        self.assertEqual(len(expected), 14)
        pooled = {name: [] for name in ENGINES}
        for run in range(1, 4):
            summary = json.loads((evidence / f'run-{run}-summary.json').read_text())
            self.assertEqual('bearer_jwt', summary['auth_mode'])
            self.assertFalse(summary['fr08_acceptance_compliant'])
            with gzip.open(evidence / f'run-{run}-raw_latencies.csv.gz', 'rt') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 5040)
            self.assertEqual(len({(r['round'], r['engine'], r['case_id']) for r in rows}), len(rows))
            for row in rows:
                self.assertEqual(row['http_status'], '200')
                self.assertEqual(row['decision'], expected[row['case_id']])
            for name in ENGINES:
                values = [float(r['client_ms']) for r in rows if r['engine'] == name]
                self.assertEqual(len(values), 1680)
                self.assertEqual(summarize_latencies(values), summary['engines'][name]['client_latency'])
                pooled[name].extend(values)
        self.assertEqual({n: summarize_latencies(v)['p95_ms'] for n, v in pooled.items()},
                         {'cedar': 4.886, 'opa': 5.298, 'keycloak': 6.861})


@unittest.skipUnless(importlib.util.find_spec('fastapi') and importlib.util.find_spec('httpx'), 'API dependencies')
class MoodleDecisionTests(unittest.IsolatedAsyncioTestCase):
    async def test_introspection_requires_active_moodle_access_token(self):
        import httpx
        from app.config import Settings
        from app.main import _make_moodle_verifier, InvalidBearerTokenError

        with patch.dict(os.environ, {'K6_ISSUER': 'https://id.test/realms/k6-lab'}, clear=True):
            settings = Settings.from_env()
        claims = dict(active=True, iss=settings.moodle_issuer, azp='k6-moodle', aud=['k6-decision-api'],
                      typ='Bearer', sub='test-id', preferred_username='sv_01')
        transport = httpx.MockTransport(lambda req: httpx.Response(200, json=claims))
        async with httpx.AsyncClient(transport=transport) as client:
            verify = _make_moodle_verifier(client, settings)
            self.assertEqual('sv_01', await verify('sample'))
            for key, value in dict(active=False, iss='other', azp='other', aud=['account'],
                                   typ='Refresh', sub='', preferred_username='').items():
                with self.subTest(key=key), patch.dict(claims, {key: value}):
                    with self.assertRaises(InvalidBearerTokenError):
                        await verify('sample')

    async def test_malformed_engine_decisions_fail_closed(self):
        import httpx
        from app.engines import CedarEngineAdapter, OpaEngineAdapter, EngineUnavailableError

        for adapter in (CedarEngineAdapter, OpaEngineAdapter):
            for data in ([], {}, {'allow': 'false', 'decision': 'deny'}, {'allow': True, 'decision': 'deny'}):
                response = {'result': data} if adapter is OpaEngineAdapter else data
                transport = httpx.MockTransport(lambda req: httpx.Response(200, json=response))
                async with httpx.AsyncClient(transport=transport) as client:
                    with self.assertRaises(EngineUnavailableError):
                        await adapter(client, 'http://engine').evaluate(
                            subject='sv_01', action='view', resource_type='course', resource_id='LMS-ATTT01')
