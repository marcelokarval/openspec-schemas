"""Offline contracts for the weekly workflow and private inventory status."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap
from typing import cast
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/version-check.yml'
NOTICE_TITLE = '[upstream-version-check] Drift detected'


def step_script(step: str, field: str = 'run') -> str:
    """Read the literal script of a named workflow step, without a YAML dependency."""
    sections = re.split(r'^      - name: ', WORKFLOW.read_text(), flags=re.MULTILINE)
    for section in sections[1:]:
        name, _, content = section.partition('\n')
        if name == step:
            match = re.search(
                rf'^( +){field}: \|\n((?:\1[ ]+[^\n]*\n|\n)+)',
                content, flags=re.MULTILINE,
            )
            if match:
                return textwrap.dedent(match[2])
    return ''


# The network is the double; run the actual github-script source as an async body.
ISSUE_FIXTURE = r'''
const fs = require('node:fs');
const { script, enabled, denyWrite, pages } = JSON.parse(fs.readFileSync(0, 'utf8'));
const calls = [];
const warnings = [];
const notices = pages.flat().filter(issue => !issue.pull_request);
const errors = (status) => Object.assign(new Error(`GitHub HTTP ${status}`), { status });
let labeled = false;
const request = (name, implementation) => async (args) => {
  calls.push(name);
  if (args.owner !== 'fixture-owner' || args.repo !== 'fixture-repo') throw errors(400);
  if (!enabled && name !== 'repos.get') throw errors(410);
  if (denyWrite && ['createLabel', 'create', 'update'].includes(name)) throw errors(403);
  return implementation(args);
};
const github = {
  rest: {
    repos: { get: request('repos.get', () => ({ data: { has_issues: enabled } })) },
    issues: {
      getLabel: request('getLabel', () => {
        if (!labeled) throw errors(404);
        return { data: { name: 'upstream-version-check' } };
      }),
      createLabel: request('createLabel', () => { labeled = true; }),
      listForRepo: request('listForRepo', ({ state, labels }) => {
        if (state !== 'open' || labels !== 'upstream-version-check') throw errors(400);
        return { data: pages[0] };
      }),
      create: request('create', ({ title, body, labels }) => {
        if (labels.length !== 1 || labels[0] !== 'upstream-version-check') throw errors(400);
        const issue = { number: 90, title, body };
        notices.push(issue);
        return { data: issue };
      }),
      update: request('update', ({ issue_number, body }) => {
        const issue = notices.find(({ number }) => number === issue_number);
        if (!issue) throw errors(404);
        issue.body = body;
        return { data: issue };
      }),
    },
  },
  paginate: async (method, args) => [...(await method(args)).data, ...pages.slice(1).flat()],
};
const context = { repo: { owner: 'fixture-owner', repo: 'fixture-repo' } };
const core = { info: () => {}, warning: (message) => warnings.push(message) };
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
(async () => {
  try {
    await new AsyncFunction('github', 'context', 'core', script)(github, context, core);
  } catch (e) {
    process.exitCode = 1;
    console.error(e.message);
  } finally {
    console.log(JSON.stringify({ calls, notices, warnings }));
  }
})();
'''


class DriftTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.summary = Path(tmp.name) / 'summary.md'
        self.outputs = Path(tmp.name) / 'outputs'
        self.summary.touch()
        self.outputs.touch()
        self.env = {
            **os.environ,
            'GITHUB_STEP_SUMMARY': str(self.summary),
            'GITHUB_OUTPUT': str(self.outputs),
            'OPENSPEC_LATEST': '2.5.0',
            'OPENSPEC_PINNED': '2.4.1',
            'SUPERPOWERS_LATEST': 'v7.2.0',
            'SUPERPOWERS_PINNED': 'v7.1.0',
            'OPENSPEC_INSTALL': 'success',
            'VALIDATE_OUTCOME': 'success',
            'QUALIFIED_OPENSPEC': '2.4.0',
            'QUALIFIED_SUPERPOWERS': 'v7.0.0',
            'NOTICE': 'true',
            'RUN_URL': 'https://github.com/fixture-owner/fixture-repo/actions/runs/2',
        }

    def shell(self, script: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ['/bin/bash', '--noprofile', '--norc', '-eo', 'pipefail', '-c', script],
            cwd=ROOT, env={**self.env, **env}, capture_output=True, text=True, timeout=5,
        )

    def issue(self, *, enabled: bool = True, deny_write: bool = False,
              pages: list[list[dict[str, object]]] | None = None, **env: str
              ) -> tuple[subprocess.CompletedProcess[str], dict[str, object]]:
        script = step_script('Open or update drift issue', 'script')
        self.assertTrue(script, 'missing issue notification script')
        node = shutil.which('node') or shutil.which('nodejs')
        if node is None:
            self.fail('the existing GitHub Script notification requires Node')
        result = subprocess.run(
            [node, '-e', ISSUE_FIXTURE],
            input=json.dumps({
                'script': script, 'enabled': enabled, 'denyWrite': deny_write, 'pages': pages or [[]],
            }),
            env={**self.env, **env}, capture_output=True, text=True, timeout=5,
        )
        decoded = cast(object, json.loads(result.stdout))
        if not isinstance(decoded, dict):
            self.fail('fixture CLI did not return an object')
        return result, cast(dict[str, object], decoded)

    def report(self, *, validation: str = 'success', **env: str) -> subprocess.CompletedProcess[str]:
        script = step_script('Report drift and decide compatibility')
        self.assertTrue(script, 'missing CI verdict script')
        return self.shell(script, VALIDATE_OUTCOME=validation, **env)

    def test_notice_success_with_issues_disabled_never_writes(self) -> None:
        result, state = self.issue(enabled=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state['calls'], ['repos.get'])
        self.assertEqual(state['notices'], [])

    def test_notice_compatible_drift_reaches_job_summary(self) -> None:
        result = self.report()
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = self.summary.read_text()
        self.assertIn('Compatibility: passed', summary)
        self.assertIn('| OpenSpec CLI | `2.5.0` | `2.4.1` | `2.5.0` | `2.4.0` |', summary)
        self.assertIn('Drift detected', summary)
        self.assertIn('notice=true', self.outputs.read_text())

    def test_notice_repeat_updates_existing_issue_on_later_page(self) -> None:
        original: dict[str, object] = {'number': 13, 'title': NOTICE_TITLE, 'body': 'previous run'}
        pull: dict[str, object] = {
            'number': 5, 'title': NOTICE_TITLE,
            'pull_request': {'url': 'https://api.github.com/repos/fixture-owner/fixture-repo/pulls/5'},
        }
        result, state = self.issue(pages=[[pull], [original]], DRIFT_SUMMARY='Compatible drift')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state['calls'], ['repos.get', 'getLabel', 'createLabel', 'listForRepo', 'update'])
        self.assertEqual(state['notices'], [{
            'number': 13, 'title': NOTICE_TITLE,
            'body': 'Compatible drift\n\n_Workflow run: https://github.com/fixture-owner/fixture-repo/actions/runs/2_',
        }])

    def test_notice_first_drift_creates_one_issue(self) -> None:
        result, state = self.issue(DRIFT_SUMMARY='Drift detected')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state['notices'], [{
            'number': 90, 'title': NOTICE_TITLE,
            'body': 'Drift detected\n\n_Workflow run: https://github.com/fixture-owner/fixture-repo/actions/runs/2_',
        }])

    def test_notice_issues_write_denial_warns_but_does_not_fail(self) -> None:
        result, state = self.issue(deny_write=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state['notices'], [])
        self.assertTrue(state['warnings'], 'write denial must be observable')

    def test_break_incompatibility_stays_failed_and_retains_qualified_pair(self) -> None:
        result = self.report(validation='failure')
        self.assertEqual(result.returncode, 1, result.stderr)
        summary = self.summary.read_text()
        self.assertIn('Compatibility: failed', summary)
        self.assertIn('| `2.4.0` |', summary)
        self.assertIn('| `v7.0.0` |', summary)
        notice, state = self.issue(enabled=False, VALIDATE_OUTCOME='failure')
        self.assertEqual(notice.returncode, 0, notice.stderr)
        self.assertEqual(state['calls'], ['repos.get'])

    def test_break_missing_release_tag_is_not_a_version(self) -> None:
        script = step_script('Get latest Superpowers release')
        self.assertTrue(script)
        valid = self.shell('curl() { printf \'%s\\n\' \'{"tag_name":"v7.2.0"}\'; }\n' + script)
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertIn('tag=v7.2.0', self.outputs.read_text())
        self.outputs.write_text('')
        for response in ('{"tag_name":null}', '{"tag_name":"v7.2.0;echo bad"}', ''):
            with self.subTest(response=response):
                failed = self.shell('curl() { printf "%s\\n" "$RELEASE"; }\n' + script, RELEASE=response)
                self.assertEqual(failed.returncode, 1, failed.stderr)
                self.assertEqual(self.outputs.read_text(), '')

    def test_break_empty_npm_result_is_not_a_version(self) -> None:
        script = step_script('Get latest OpenSpec CLI version')
        self.assertTrue(script)
        result = self.shell('npm() { printf \'\\n\'; }\n' + script)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.outputs.read_text(), '')

    def test_break_lookup_unknown_is_not_green_when_schema_passes(self) -> None:
        result = self.report(SUPERPOWERS_LATEST='')
        self.assertEqual(result.returncode, 2, result.stderr)
        summary = self.summary.read_text()
        self.assertIn('Compatibility: passed', summary)
        self.assertIn('Lookup failed: Superpowers', summary)
        self.assertIn('| Superpowers | unknown | `v7.1.0` | unknown | `v7.0.0` |', summary)

    def test_local_status_separates_versions_without_using_ci_or_installing(self) -> None:
        inventory = {
            'catalog': {
                'installed': 'v1', 'reviewed': 'v2', 'detected': 'v3', 'qualified': 'v2',
                'compatibility': 'unknown', 'migration': 'review required',
            },
        }
        result = self.shell('printf \'%s\\n\' "$INVENTORY" | python3 bridge/drift.py status',
                            INVENTORY=json.dumps(inventory))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            '| catalog | `v1` | `v2` | `v3` | `v2` | unknown | review required |', result.stdout,
        )
        self.assertEqual(self.summary.read_text(), '')
        self.assertEqual(self.outputs.read_text(), '')
