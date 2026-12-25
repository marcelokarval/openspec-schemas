"""CLI regressions with an isolated Git fixture and typed evidence builders."""

import json
import hashlib
from pathlib import Path
import subprocess
import tempfile
from typing import Literal, TypedDict, cast, overload
import unittest

from test_task_dag import MARKER, microcontract

GUARD = Path(__file__).resolve().parents[1] / 'superpowers-bridge/scripts/bridge_guard.py'

# Details, valid GREEN/characterization, valid RED with an expected assertion.
COLLECTION_CASES: tuple[tuple[str, bool, bool], ...] = (
    ('collected 0 items / 1 error', False, False),
    ('collected 2 items / 1 error\n2 passed', False, False),
    ('1 failed\n=== collected 2 items / 1 error in 0.01s ===', False, False),
    ('collected 2 items / 1 skipped\n1 passed', False, False),
    ('collected 1 item\n2 passed', False, False),
    ('2 failed\n1 test collected in 0.01s', False, False),
    ('collected 2 items / 1 deselected / 1 selected\n2 passed', False, False),
    ('collected 2 items / 1 deselected / 1 selected\n2 failed', False, False),
    ('collected 2 items\n2 passed, 1 deselected', False, False),
    ('collected 2 items / 1 deselected / 2 selected\n2 passed', False, False),
    ('collected 3 items / 1 deselected / 2 selected\n2 passed, 2 deselected', False, False),
    ('collected 1 item\ncollected 2 items\n1 passed', False, False),
    ('collected 2 items / 1 deselected / 0 selected\n1 passed', False, False),
    ('collected 2 items / 1 deselected / 1 selected\n1 passed, 1 deselected', True, False),
    ('collected 2 items / 1 deselected / 1 selected\n1 failed, 1 deselected', False, True),
    ('collected 1 item\n1 passed, 0 errors', True, False),
    ('collected 1 item\nRan 2 tests\nOK', False, False),
    ('=== 2 passed, 1 deselected in 0.01s ===\ncollected 3 items / 1 deselected / 2 selected', True, False),
    ('collected 2 items\n1 passed', True, False),
    ('collected 1 item / 1 error from the SQLite fixture\n2 passed', True, False),
)


class GuardResult(dict[str, object]):
    """Expose the CLI's text fields, checking values when a test reads them."""

    @overload
    def __getitem__(self, key: Literal['candidate', 'message', 'status']) -> str: ...

    @overload
    def __getitem__(self, key: str) -> object: ...

    def __getitem__(self, key: str) -> object:
        value = super().__getitem__(key)
        if key in ('candidate', 'message', 'status') and not isinstance(value, str):
            raise AssertionError(f'guard returned non-text {key}')
        return value

    def candidate_or(self, fallback: str) -> str:
        """Read the candidate digest when present, otherwise use the fixture fallback."""
        return self['candidate'] if 'candidate' in self else fallback


def guard_result(stdout: str) -> GuardResult:
    """Decode the guard's JSON object for typed assertions in CLI fixtures."""
    value = cast(object, json.loads(stdout))
    if not isinstance(value, dict):
        raise AssertionError('guard result is not an object')
    fields = cast(dict[object, object], value)
    if not all(isinstance(key, str) for key in fields):
        raise AssertionError('guard result contains a non-text key')
    return GuardResult(cast(dict[str, object], fields))


def decoded_strings(value: object) -> list[str]:
    """Return all string values and keys, including nested diagnostic fields."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in cast(list[object], value) for text in decoded_strings(item)]
    if isinstance(value, dict):
        return [text for key, item in cast(dict[object, object], value).items()
                for part in (key, item) for text in decoded_strings(part)]
    return []


class TestObservation(TypedDict):
    """A synthetic observation of one command's result in a guard fixture."""

    command: str
    outcome: str
    details: str


class TestRunEvidence(TypedDict):
    """The base fields of a synthetic RED/GREEN task record."""

    id: str
    plan: str
    red: TestObservation
    green: TestObservation


class TaskEvidence(TestRunEvidence, total=False):
    """A task record optionally linked to material rule scenario proofs."""

    rule_scenarios: list[dict[str, str]]


class Evidence(TypedDict):
    """The complete guard evidence fixture for ordinary RED/GREEN runs."""

    candidate: str
    tasks: list[TaskEvidence]
    structural: dict[str, str]
    review: dict[str, str]
    unresolved: list[str]


class GuardFixture(unittest.TestCase):
    """Common staging and subprocess helpers; owns no test cases."""

    def setUp(self) -> None:
        """Create a disposable Git repository and a change directory."""
        self.tmp: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'repo ; dollar$'
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'custom-base')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '--allow-empty', '-qm', 'base')
        self.change = self.repo / 'openspec/changes/example ; $name'
        self.change.mkdir(parents=True)

    def git(self, *args: str) -> str:
        """Run Git against the disposable fixture and return trimmed stdout."""
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def run_guard(self, command: str = 'preflight', base: str = 'custom-base',
                  change: Path | None = None, script: Path = GUARD) -> tuple[int, GuardResult]:
        """Invoke the real CLI with fixture paths and decode its status and report."""
        proc = subprocess.run(['/usr/bin/python3', str(script), command, '--repo', str(self.repo),
                               '--base', base, '--change', str(change or self.change)],
                              capture_output=True, text=True)
        self.assertTrue(proc.stdout, proc.stderr)
        return proc.returncode, guard_result(proc.stdout)

    def artifacts(self) -> None:
        """Write the default one-task legacy plan, spec, and candidate inputs."""
        for name in ('brainstorm.md', 'proposal.md', 'design.md', 'plan.md'):
            (self.change / name).write_text('content\n')
        (self.change / 'tasks.md').write_text('- [X] 1.1 First\n')
        spec = self.change / 'specs/example/spec.md'
        spec.parent.mkdir(parents=True)
        spec.write_text('spec\n')
        (self.repo / 'implementation.py').write_text('implementation\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [{'path': 'implementation.py', 'state': 'present'}]}))
        (self.change / 'plan.md').write_text('## Task 1.1\nPlan implementation\n')

    def verdict(self, digest: str, decision: str = '- [x] PASS',
                checks: str = '- [x] structural\n- [x] tests\n- [x] review') -> Evidence:
        """Write a synthetic verdict bound to the digest and return its evidence."""
        (self.change / 'verify.md').write_text(
            f'## Candidate\n{digest}\n\n## Mandatory checks\n{checks}\n\n## Overall Decision\n{decision}\n')
        evidence: Evidence = {'candidate': digest, 'tasks': [{'id': '1.1', 'plan': '1.1',
                    'red': {'command': 'test red', 'outcome': 'expected_failure', 'details': 'expected assertion'},
                    'green': {'command': 'test green', 'outcome': 'passed', 'details': 'all checks passed'}}],
                    'structural': {'command': 'validate', 'result': 'pass'},
                    'review': {'reviewer': 'independent reviewer', 'status': 'pass', 'candidate': digest},
                    'unresolved': []}
        (self.change / 'evidence.json').write_text(json.dumps(evidence))
        return evidence


class CoverageGuardTest(GuardFixture):
    """Coverage-aware CLI behavior in a deterministic disposable repository."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'repo'
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'custom-base')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '--allow-empty',
                        '-qm', 'base'], check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        self.change = self.repo / 'openspec/changes/example'
        self.change.mkdir(parents=True)

    def test_b21_02_r2_directory_stability_until_file_checks(self) -> None:
        self.coverage_fixture()
        (self.change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        plan = self.change / 'plan.md'
        plan.write_text(plan.read_text().replace(MARKER, MARKER + 'Bridge rule contract: 1\n')
                        .replace('\n## Candidate coverage', '\nRule scenario: BR-LIMIT => AC-OVER\n'
                                 'Rule readiness: ready\n\n## Candidate coverage'))
        spec = self.change / 'specs/example/spec.md'
        original = ('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                    'Decision: approved\n#### Scenario: Limit\nScenario ID: AC-OVER\n')
        spec.write_text(original)
        injected = spec.parent / 'new/spec.md'
        wrapper = '''import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
import bridge_guard as guard
phase, repo, change, added, source, snapshot, mode = sys.argv[2:]
added, source = Path(added), Path(source)
directory_id = (os.stat(source.parent).st_dev, os.stat(source.parent).st_ino)
original_visit, original_check, original_stamps = guard.visit_specs, guard.check_spec_set, guard.check_read_stamps
original_scandir = os.scandir
visits = 0
after_check = False
fired = False
def mutate():
    global fired
    if fired: return
    fired = True
    if mode == 'edit':
        source.write_text(source.read_text() + '\\nchanged\\n')
    else:
        added.parent.mkdir()
        added.write_text(source.read_text())
class Scan:
    def __init__(self, fd):
        self.fd = fd
        self.inner = original_scandir(fd)
    def __enter__(self):
        return self.inner.__enter__()
    def __exit__(self, *args):
        result = self.inner.__exit__(*args)
        if mode == 'during' and visits == 2 and isinstance(self.fd, int):
            st = os.fstat(self.fd)
            if (st.st_dev, st.st_ino) == directory_id: mutate()
        return result
def scan(fd): return Scan(fd)
def visit(root, prefix, fn, *, claims=None, dir_stamps=None):
    global visits
    if claims is None: visits += 1
    return original_visit(root, prefix, fn, claims=claims, dir_stamps=dir_stamps)
def check(root, prefix, expected):
    global after_check
    result = original_check(root, prefix, expected)
    after_check = True
    return result
def stamps(value):
    if after_check and mode in ('late', 'edit'): mutate()
    return original_stamps(value)
guard.os.scandir, guard.visit_specs, guard.check_spec_set, guard.check_read_stamps = scan, visit, check, stamps
sys.argv = [sys.argv[1], 'project', '--phase', phase, '--repo', repo, '--base', 'custom-base',
            '--change', change, '--require-coverage', '--snapshot', snapshot, '--holds-for', snapshot,
            '--format', 'json']
rc = guard.main()
if mode != 'stable' and not fired: raise RuntimeError('mutation hook did not fire')
raise SystemExit(rc)
'''
        for phase in ('planning', 'preflight'):
            for mode in ('stable', 'during', 'late', 'edit'):
                with self.subTest(phase=phase, mode=mode):
                    code, receipt = self.qualified_command(phase)
                    self.assertEqual(code, 0, receipt)
                    snapshot = cast(dict[str, str], receipt['projection_snapshot'])['id']
                    p = subprocess.run(['/usr/bin/python3', '-B', '-c', wrapper, str(GUARD), phase,
                                        str(self.repo), str(self.change), str(injected), str(spec), snapshot, mode],
                                       capture_output=True, text=True)
                    try:
                        self.assertTrue(p.stdout, p.stderr)
                        result = json.loads(p.stdout)
                        self.assertEqual(p.returncode, 0 if mode == 'stable' else 1, result)
                        if mode == 'stable':
                            self.assertEqual(result['front'], ['1.1'])
                        else:
                            self.assertNotIn('front', result)
                            if mode != 'edit':
                                code, fresh = self.qualified_command(phase)
                                self.assertEqual((code, fresh.get('code')), (1, 'invalid_input'))
                    finally:
                        if injected.exists():
                            injected.unlink()
                            injected.parent.rmdir()
                        spec.write_text(original)

    def test_b21_02_r1_spec_set_changes_during_projection(self) -> None:
        self.coverage_fixture()
        (self.change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        plan = self.change / 'plan.md'
        plan.write_text(plan.read_text().replace(MARKER, MARKER + 'Bridge rule contract: 1\n')
                        .replace('\n## Candidate coverage', '\nRule scenario: BR-LIMIT => AC-OVER\n'
                                 'Rule readiness: ready\n\n## Candidate coverage'))
        spec = self.change / 'specs/example/spec.md'
        spec.write_text('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                        'Decision: approved\n#### Scenario: Limit\nScenario ID: AC-OVER\n')
        injected = self.change / 'specs/added/spec.md'
        wrapper = '''import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
import bridge_guard as guard
original = guard.visit_specs
added = Path(sys.argv[5])
source = Path(sys.argv[6])
def inject(root, prefix, visit, *, claims=None, dir_stamps=None):
    original(root, prefix, visit, claims=claims, dir_stamps=dir_stamps)
    if claims is None and not added.exists():
        added.parent.mkdir()
        added.write_text(source.read_text())
guard.visit_specs = inject
sys.argv = [sys.argv[1], 'project', '--phase', sys.argv[2], '--repo', sys.argv[3],
            '--base', 'custom-base', '--change', sys.argv[4], '--require-coverage',
            '--snapshot', sys.argv[7], '--holds-for', sys.argv[7], '--format', 'json']
raise SystemExit(guard.main())
'''
        for phase in ('planning', 'preflight'):
            with self.subTest(phase=phase):
                code, initial = self.qualified_command(phase)
                self.assertEqual(code, 0, initial)
                snapshot = cast(dict[str, str], initial['projection_snapshot'])['id']
                p = subprocess.run(['/usr/bin/python3', '-B', '-c', wrapper, str(GUARD), phase,
                                    str(self.repo), str(self.change), str(injected), str(spec), snapshot],
                                   capture_output=True, text=True)
                try:
                    result = json.loads(p.stdout)
                    self.assertEqual(p.returncode, 1, result)
                    self.assertNotIn('front', result)
                    code, fresh = self.qualified_command(phase)
                    self.assertEqual((code, fresh.get('code')), (1, 'invalid_input'))
                finally:
                    if injected.exists():
                        injected.unlink()
                        injected.parent.rmdir()

    def test_b21_02_guard_projection_snapshot(self) -> None:
        self.coverage_fixture()
        (self.change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        code, receipt = self.qualified_command('preflight')
        self.assertEqual(code, 0, receipt)
        self.assertEqual(receipt.get('projection_mode'), 'marked')
        snapshot = cast(dict[str, str], receipt['projection_snapshot'])['id']
        cmd = ['/usr/bin/python3', str(GUARD), 'project', '--phase', 'preflight',
               '--repo', str(self.repo), '--base', 'custom-base', '--change', str(self.change),
               '--require-coverage', '--snapshot', snapshot, '--format', 'json']
        missing = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(json.loads(missing.stdout)['code'], 'holds_indeterminate')
        ok = subprocess.run(cmd + ['--holds-for', snapshot], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertEqual(json.loads(ok.stdout)['front'], ['1.1'])
        plan = self.change / 'plan.md'
        plan.write_text(plan.read_text().replace('Deliver a slice', 'Deliver a different slice'))
        stale = subprocess.run(cmd + ['--holds-for', snapshot], capture_output=True, text=True)
        self.assertEqual(stale.returncode, 1)
        self.assertEqual(json.loads(stale.stdout)['code'], 'stale_projection_snapshot')

    def test_b21_02_failed_preflight_is_not_task_filter(self) -> None:
        self.coverage_fixture()
        (self.change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        separate = self.change.parent / 'separate-b'
        separate.mkdir()
        for name in ('brainstorm.md', 'proposal.md', 'design.md', 'tasks.md', 'candidate-manifest.json'):
            (separate / name).write_bytes((self.change / name).read_bytes())
        target_spec = separate / 'specs/example/spec.md'
        target_spec.parent.mkdir(parents=True)
        target_spec.write_bytes((self.change / 'specs/example/spec.md').read_bytes())
        (separate / 'plan.md').write_text((self.change / 'plan.md').read_text().replace(
            '"path": "src", "kind": "directory"', '"path": "src/a.txt", "kind": "file"'))
        code, receipt = self.qualified_command('preflight')
        self.assertEqual(code, 0, receipt)
        snapshot = cast(dict[str, str], receipt['projection_snapshot'])['id']
        (self.repo / 'src/b.txt').write_text('unaccounted output\n')
        cmd = ['/usr/bin/python3', str(GUARD), 'project', '--phase', 'preflight',
               '--repo', str(self.repo), '--base', 'custom-base', '--change', str(self.change),
               '--require-coverage', '--snapshot', snapshot, '--holds-for', snapshot, '--format', 'json']
        p = subprocess.run(cmd, capture_output=True, text=True)
        result = json.loads(p.stdout)
        self.assertEqual(p.returncode, 1, result)
        self.assertIn(result['code'], ('coverage_incomplete', 'coverage_indeterminate'))
        self.assertNotIn('front', result)
        b = subprocess.run(['/usr/bin/python3', str(GUARD), 'preflight', '--repo', str(self.repo),
                            '--base', 'custom-base', '--change', str(separate), '--require-coverage'],
                           capture_output=True, text=True)
        self.assertEqual(b.returncode, 0, b.stdout)
        b_id = json.loads(b.stdout)['projection_snapshot']['id']
        b_project = subprocess.run(['/usr/bin/python3', str(GUARD), 'project', '--phase', 'preflight',
                                    '--repo', str(self.repo), '--base', 'custom-base', '--change', str(separate),
                                    '--require-coverage', '--snapshot', b_id, '--holds-for', b_id,
                                    '--format', 'json'], capture_output=True, text=True)
        self.assertEqual(b_project.returncode, 0, b_project.stdout)
        self.assertEqual(json.loads(b_project.stdout)['front'], ['1.1'])

    def test_b21_r3_resolved_rule_source_is_readonly_without_duplicate(self) -> None:
        self.coverage_fixture()
        (self.change / 'specs/example/spec.md').write_text(
            '## ADDED Requirements\n### Requirement: Consumer\n'
            'Rule reference: BR-LIMIT => policies/limits.md#limit\n'
            '#### Scenario: Local case\nScenario ID: AC-LOCAL\n')
        source = self.repo / 'policies/limits.md'
        source.parent.mkdir()
        source.write_text('### Requirement: Limit {#limit}\nRule: BR-LIMIT\nDecision: approved\n'
                          '#### Scenario: Reject over limit\nScenario ID: AC-OVER\n')
        self.git('add', 'policies/limits.md')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'rule fixture'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        base = self.git('rev-parse', 'HEAD')
        link = ('Rule scenario: BR-LIMIT => AC-OVER\nRule scenario: BR-LIMIT => AC-LOCAL\n'
                'Rule readiness: ready\n')
        for variant in ('separate', 'output', 'exclusion', 'ancestor-output', 'descendant-output'):
            with self.subTest(variant=variant):
                slices = [{'id': 'first', 'task_ids': ['1.1'],
                           'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                           'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]
                plan = MARKER + 'Bridge rule contract: 1\n' + microcontract('1.1', writes='src/a.txt') + link
                tasks = '- [x] 1.1 First\n'
                manifest = [{'path': 'src/a.txt', 'state': 'present'}]
                if variant != 'separate':
                    second_write = {'output': 'policies/limits.md', 'exclusion': 'none',
                                    'ancestor-output': 'policies',
                                    'descendant-output': 'policies/limits.md/child'}[variant]
                    second = {'id': 'second', 'task_ids': ['1.2'],
                              'inventory': [{'path': 'policies', 'kind': 'directory'}], 'required_inputs': [],
                              'outputs': ([{'path': second_write, 'state': 'present'}]
                                          if variant != 'exclusion' else []),
                              'exclusions': ([{'path': 'policies/limits.md', 'reason': 'other owner'}]
                                             if variant == 'exclusion' else [])}
                    if variant == 'exclusion':
                        second['dispositions'] = [{'path': 'policies/limits.md', 'kind': 'excluded',
                            'evidence_id': 'owner-exclude-rule', 'base': base, 'before': 'present',
                            'sha256': None, 'mode': '100644'}]
                    else:
                        manifest.append({'path': second_write, 'state': 'present'})
                    slices.append(second)
                    plan += microcontract('1.2', writes=second_write)
                    tasks += '- [x] 1.2 Second\n'
                (self.change / 'plan.md').write_text(plan + '\n## Candidate coverage\n```json\n'
                    + json.dumps({'version': 1, 'slices': slices}) + '\n```\n')
                (self.change / 'tasks.md').write_text(tasks)
                (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': manifest}))
                for command in ('planning', 'preflight', 'candidate'):
                    code, result = self.qualified_command(command)
                    self.assertEqual(code, 0 if variant == 'separate' else 1, result)
                    if variant != 'separate':
                        self.assertEqual(result['code'], 'invalid_input')
                        self.assertNotIn('candidate', result)
                if variant == 'separate':
                    evidence = self.verdict(result['candidate'])
                    evidence['tasks'][0]['rule_scenarios'] = [
                        {'rule': 'BR-LIMIT', 'scenario': 'AC-OVER', 'proof': 'policy_test'},
                        {'rule': 'BR-LIMIT', 'scenario': 'AC-LOCAL', 'proof': 'policy_test'}]
                    (self.change / 'evidence.json').write_text(json.dumps(evidence))
                code, result = self.qualified_command('verify')
                self.assertEqual(code, 0 if variant == 'separate' else 1, result)
                if variant != 'separate':
                    self.assertEqual(result['code'], 'invalid_input')
                    self.assertNotIn('candidate', result)
        spec_path = 'openspec/changes/example/specs/example/spec.md'
        spec_scope = {'version': 1, 'slices': [{'id': 'first', 'task_ids': ['1.1'],
                      'inventory': [{'path': spec_path, 'kind': 'file'}], 'required_inputs': [],
                      'outputs': [{'path': spec_path, 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + 'Bridge rule contract: 1\n'
            + microcontract('1.1', writes=spec_path) + link + '\n## Candidate coverage\n```json\n'
            + json.dumps(spec_scope) + '\n```\n')
        (self.change / 'tasks.md').write_text('- [x] 1.1 First\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': spec_path, 'state': 'present'}]}))
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            code, result = self.qualified_command(command)
            self.assertEqual(code, 1, result)
            self.assertEqual(result['code'], 'invalid_input')
            self.assertNotIn('candidate', result)

    def test_b21_01_r4_canonical_inputs_reject_exclusions_without_rule_opt_in(self) -> None:
        self.coverage_fixture()
        change = 'openspec/changes/example'
        for artifact in ('design.md', 'specs/example/spec.md', 'specs/example', 'specs/example/spec.md/child'):
            with self.subTest(artifact=artifact):
                self.assert_canonical_coverage_claim(f'{change}/{artifact}', write=False)

    def test_b21_01_r4_canonical_inputs_reject_outputs_without_rule_opt_in(self) -> None:
        self.coverage_fixture()
        change = 'openspec/changes/example'
        for artifact in ('design.md', 'specs/example/spec.md', 'specs/example', 'specs/example/spec.md/child'):
            with self.subTest(artifact=artifact):
                self.assert_canonical_coverage_claim(f'{change}/{artifact}', write=True)

    def test_b21_01_r4_canonical_inputs_allow_exclusion_of_spec_sibling(self) -> None:
        self.coverage_fixture()
        sibling = 'openspec/changes/example/specs/example/spec.md.notes'
        (self.repo / sibling).write_text('auxiliary notes\n')
        (self.repo / sibling).chmod(0o644)
        scope = {'version': 1, 'slices': [{'id': 'first', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}, {'path': sibling, 'kind': 'file'}],
                 'required_inputs': [], 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': [{'path': sibling, 'reason': 'other owner'}],
                 'dispositions': [{'path': sibling, 'kind': 'excluded', 'evidence_id': 'owner-notes',
                                   'base': self.git('rev-parse', 'HEAD'), 'before': 'absent',
                                   'sha256': None, 'mode': '100644'}]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        for command in ('planning', 'preflight', 'candidate'):
            code, result = self.qualified_command(command)
            self.assertEqual(code, 0, result)
        self.verdict(result['candidate'])
        code, result = self.qualified_command('verify')
        self.assertEqual(code, 0, result)

    def assert_canonical_coverage_claim(self, path: str, *, write: bool) -> None:
        slices = [{'id': 'first', 'task_ids': ['1.1'],
                   'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                   'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []},
                  {'id': 'second', 'task_ids': ['1.2'],
                   'inventory': [{'path': path, 'kind': 'file'}], 'required_inputs': [],
                   'outputs': [{'path': path, 'state': 'absent'}] if write else [],
                   'exclusions': [] if write else [{'path': path, 'reason': 'other owner'}]}]
        (self.change / 'tasks.md').write_text('- [x] 1.1 First\n- [x] 1.2 Second\n')
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + microcontract('1.2', writes=path if write else 'none') + '\n## Candidate coverage\n```json\n'
            + json.dumps({'version': 1, 'slices': slices}) + '\n```\n')
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(command=command):
                code, result = self.qualified_command(command)
                self.assertEqual((code, result['status'], result.get('code')), (1, 'error', 'invalid_input'))
                self.assertNotIn('candidate', result)

    def test_b21_r2_omitted_present_addition_still_needs_provenance(self) -> None:
        self.coverage_fixture()
        target = self.repo / 'src/new.txt'
        target.write_bytes(b'unreconciled addition\n')
        target.chmod(0o644)
        outputs = [{'path': 'src/a.txt', 'state': 'present'}, {'path': 'src/new.txt', 'state': 'present'}]
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': outputs, 'exclusions': []}]}
        plan = self.change / 'plan.md'
        manifest = self.change / 'candidate-manifest.json'
        def save_plan() -> None:
            plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt, src/new.txt')
                + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        save_plan()
        manifest.write_text(json.dumps({'paths': outputs[:1]}))
        code, omitted = self.qualified_candidate()
        self.assertEqual(code, 1, omitted)
        self.assertEqual(omitted['code'], 'coverage_indeterminate')
        coverage = cast(dict[str, object], omitted['coverage'])
        omissions = cast(dict[str, object], coverage['omissions'])
        uncertainty = cast(dict[str, object], coverage['uncertainties'])
        self.assertEqual(omissions['details'], [{'reason': 'omitted', 'path': 'src/new.txt'}])
        self.assertGreater(cast(int, uncertainty['observed']), 0)
        manifest.write_text(json.dumps({'paths': outputs}))
        code, included = self.qualified_candidate()
        self.assertEqual(code, 1, included)
        self.assertEqual(included['code'], 'coverage_indeterminate')
        scope['slices'][0]['dispositions'] = [{
            'path': 'src/new.txt', 'kind': 'addition', 'evidence_id': 'owner-r2-add',
            'base': self.git('rev-parse', 'HEAD'), 'before': 'absent',
            'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'mode': '100644'}]
        save_plan()
        code, reconciled = self.qualified_candidate()
        self.assertEqual(code, 0, reconciled)
        manifest.write_text(json.dumps({'paths': outputs[:1]}))
        code, pure_omission = self.qualified_candidate()
        self.assertEqual(code, 1, pure_omission)
        self.assertEqual(pure_omission['code'], 'coverage_incomplete')
        pure_coverage = cast(dict[str, object], pure_omission['coverage'])
        self.assertEqual(cast(dict[str, object], pure_coverage['uncertainties'])['observed'], 0)

    def test_b21_r2_bound_readonly_input_cannot_be_output_or_exclusion(self) -> None:
        self.coverage_fixture()
        (self.change / 'specs/example/spec.md').write_text(
            '## ADDED Requirements\n### Requirement: Consumer\n'
            'Rule reference: BR-LIMIT => policies/limits.md#limit\n'
            '#### Scenario: Local case\nScenario ID: AC-LOCAL\n')
        rule = self.repo / 'policies/limits.md'
        rule.parent.mkdir()
        rule.write_text('### Requirement: Limit {#limit}\nRule: BR-LIMIT\nDecision: approved\n'
                        '#### Scenario: Reject over limit\nScenario ID: AC-OVER\n')
        self.git('add', 'policies/limits.md')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'rule fixture'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        link = ('Rule scenario: BR-LIMIT => AC-OVER\nRule scenario: BR-LIMIT => AC-LOCAL\n'
                'Rule readiness: ready\n')
        required = ['policies/limits.md']
        for variant in ('separate', 'same-output', 'cross-output', 'cross-exclusion'):
            with self.subTest(variant=variant):
                first_write = 'policies/limits.md' if variant == 'same-output' else 'src/a.txt'
                first_inventory = [{'path': 'policies', 'kind': 'directory'}] if variant == 'same-output' else [
                    {'path': 'src', 'kind': 'directory'}]
                slices = [{'id': 'first', 'task_ids': ['1.1'], 'inventory': first_inventory,
                           'required_inputs': required, 'outputs': [{'path': first_write, 'state': 'present'}],
                           'exclusions': []}]
                plan = MARKER + 'Bridge rule contract: 1\n' + microcontract('1.1', writes=first_write) + link
                tasks = '- [x] 1.1 First\n'
                if variant.startswith('cross-'):
                    second_write = 'policies/limits.md' if variant == 'cross-output' else 'none'
                    slices.append({'id': 'second', 'task_ids': ['1.2'],
                                   'inventory': [{'path': 'policies', 'kind': 'directory'}],
                                   'required_inputs': [],
                                   'outputs': ([{'path': second_write, 'state': 'present'}]
                                               if second_write != 'none' else []),
                                   'exclusions': ([{'path': 'policies/limits.md', 'reason': 'separate owner'}]
                                                  if variant == 'cross-exclusion' else [])})
                    plan += microcontract('1.2', writes=second_write)
                    tasks += '- [x] 1.2 Second\n'
                plan += '\n## Candidate coverage\n```json\n' + json.dumps({'version': 1, 'slices': slices}) + '\n```\n'
                (self.change / 'plan.md').write_text(plan)
                (self.change / 'tasks.md').write_text(tasks)
                manifest = [{'path': first_write, 'state': 'present'}]
                if variant == 'cross-output':
                    manifest.append({'path': 'policies/limits.md', 'state': 'present'})
                (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': manifest}))
                for command in ('planning', 'preflight', 'candidate'):
                    code, result = self.qualified_command(command)
                    self.assertEqual(code, 0 if variant == 'separate' else 1, result)
                    if variant != 'separate':
                        self.assertEqual(result['code'], 'invalid_input')
                        self.assertNotIn('candidate', result)

    def test_b21_r2_receipt_reports_scoped_inventory_and_exclusion_reference(self) -> None:
        self.coverage_fixture()
        excluded = self.repo / 'src/unrelated.txt'
        excluded.write_text('private excluded bytes\n')
        base = self.git('rev-parse', 'HEAD')
        reason = 'private owner justification not for the public receipt'
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': [{'path': 'src/unrelated.txt', 'reason': reason}],
                 'dispositions': [{'path': 'src/unrelated.txt', 'kind': 'excluded',
                      'evidence_id': 'owner-exclusion-1', 'base': base, 'before': 'absent',
                      'sha256': None, 'mode': '100644'}]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage.get('inventory'), [{'path': 'src', 'kind': 'directory'}])
        self.assertEqual(coverage.get('exclusions'), ['src/unrelated.txt'])
        self.assertEqual(coverage.get('exclusion_details'), [{
            'path': 'src/unrelated.txt', 'reason_code': 'declared_exclusion',
            'reason_ref': 'plan.md#candidate-coverage',
            'reason_sha256': hashlib.sha256(reason.encode()).hexdigest()}])
        self.assertNotIn(reason, json.dumps(coverage))
        self.assertNotIn('private excluded bytes', json.dumps(coverage))

    def test_b21_r1_resolved_canonical_specs_and_rule_sources_all_phases(self) -> None:
        self.coverage_fixture()
        spec = self.change / 'specs/example/spec.md'
        spec.write_text('## ADDED Requirements\n### Requirement: Consumer\n'
                        'Rule reference: BR-LIMIT => policies/limits.md#limit\n'
                        '#### Scenario: Local case\nScenario ID: AC-LOCAL\n')
        rule = self.repo / 'policies/limits.md'
        rule.parent.mkdir()
        rule.write_text('### Requirement: Limit {#limit}\nRule: BR-LIMIT\nDecision: approved\n'
                        '#### Scenario: Reject over limit\nScenario ID: AC-OVER\n')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}],
                 'required_inputs': ['openspec/changes/example/specs/example/spec.md', 'policies/limits.md'],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + 'Bridge rule contract: 1\n'
            + microcontract('1.1', writes='src/a.txt')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule scenario: BR-LIMIT => AC-LOCAL\n'
            + 'Rule readiness: ready\n\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        no_repo = subprocess.run(['/usr/bin/python3', str(GUARD), 'planning', '--change', str(self.change),
                                  '--require-coverage'], capture_output=True, text=True)
        self.assertEqual(no_repo.returncode, 1, no_repo.stderr + no_repo.stdout)
        self.assertIn('--repo', guard_result(no_repo.stdout)['message'])
        for command in ('planning', 'preflight', 'candidate'):
            code, result = self.qualified_command(command)
            self.assertEqual(code, 0, result)
        digest = result['candidate']
        evidence = self.verdict(digest)
        evidence['tasks'][0]['rule_scenarios'] = [
            {'rule': 'BR-LIMIT', 'scenario': 'AC-OVER', 'proof': 'policy_test'},
            {'rule': 'BR-LIMIT', 'scenario': 'AC-LOCAL', 'proof': 'policy_test'}]
        (self.change / 'evidence.json').write_text(json.dumps(evidence))
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)
        source_bytes = rule.read_bytes()
        spec_bytes = spec.read_bytes()
        drift_script = '''import pathlib, sys
sys.path.insert(0, sys.argv[1])
import bridge_guard as guard
original = guard.safe_read
target = sys.argv[5]
def drifting(root, path, *args, **kwargs):
    result = original(root, path, *args, **kwargs)
    if isinstance(path, str) and path.endswith(target):
        pathlib.Path(root, path).write_bytes(result + b'\\nconcurrent drift\\n')
    return result
guard.safe_read = drifting
sys.argv = ['guard', sys.argv[2], '--repo', sys.argv[3], '--base', 'custom-base',
            '--change', sys.argv[4], '--require-coverage']
raise SystemExit(guard.main())
'''
        for target in ('policies/limits.md', 'specs/example/spec.md'):
            for command in ('planning', 'preflight', 'candidate', 'verify'):
                with self.subTest(target=target, command=command):
                    rule.write_bytes(source_bytes)
                    spec.write_bytes(spec_bytes)
                    proc = subprocess.run(['/usr/bin/python3', '-B', '-c', drift_script, str(GUARD.parent),
                                           command, str(self.repo), str(self.change), target], capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
                    drifted = guard_result(proc.stdout)
                    self.assertEqual(drifted['code'], 'coverage_indeterminate')
                    self.assertNotIn('candidate', drifted)
        rule.write_bytes(source_bytes)
        spec.write_bytes(spec_bytes)
        count_script = '''import sys
sys.path.insert(0, sys.argv[1])
import bridge_guard as guard
original = guard.safe_read
counts = {'policies/limits.md': 0, 'specs/example/spec.md': 0}
def counting(root, path, *args, **kwargs):
    if isinstance(path, str):
        for suffix in counts:
            if path.endswith(suffix):
                counts[suffix] += 1
    return original(root, path, *args, **kwargs)
guard.safe_read = counting
sys.argv = ['guard', sys.argv[2], '--repo', sys.argv[3], '--base', 'custom-base',
            '--change', sys.argv[4], '--require-coverage']
status = guard.main()
assert counts == {'policies/limits.md': 1, 'specs/example/spec.md': 1}, counts
raise SystemExit(status)
'''
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            proc = subprocess.run(['/usr/bin/python3', '-B', '-c', count_script, str(GUARD.parent),
                                   command, str(self.repo), str(self.change)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        plan = self.change / 'plan.md'
        original_plan = plan.read_text()
        independent_scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                             'inventory': [{'path': 'src', 'kind': 'directory'},
                                           {'path': 'policies', 'kind': 'directory'}],
                             'required_inputs': ['openspec/changes/example/specs/example/spec.md', 'policies/limits.md'],
                             'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        plan.write_text(original_plan.split('```json\n', 1)[0] + '```json\n' + json.dumps(independent_scope) + '\n```\n')
        code, independent = self.qualified_command('candidate')
        self.assertEqual(code, 1, independent)
        self.assertEqual(independent['code'], 'coverage_indeterminate')
        self.assertNotIn('candidate', independent)
        plan.write_text(original_plan)
        rule.write_text(rule.read_text() + '\nBound source changed.\n')
        code, stale = self.qualified_command('verify')
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'stale_candidate')
        unresolved = self.repo / 'policies/unresolved.md'
        unresolved.write_text('not a resolved rule source\n')
        plan = self.change / 'plan.md'
        original_plan = plan.read_text()
        plan.write_text(original_plan.replace('"policies/limits.md"', '"policies/unresolved.md"'))
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            code, rejected = self.qualified_command(command)
            self.assertEqual(code, 1, rejected)
            self.assertEqual(rejected['code'], 'invalid_input')
            self.assertNotIn('candidate', rejected)
        if Path('/usr/bin/strace').exists():
            trace = Path(self.tmp.name) / 'unresolved.trace'
            control = Path(self.tmp.name) / 'unresolved-control.trace'
            common = ['/usr/bin/strace', '-f', '-yy', '-e', 'trace=file,getdents64,read,execve']
            negative = subprocess.run([*common, '-o', str(control), '/usr/bin/python3', '-B', '-c',
                                       'import pathlib,sys; pathlib.Path(sys.argv[1]).read_bytes()', str(unresolved)],
                                      capture_output=True, text=True)
            self.assertEqual(negative.returncode, 0, negative.stderr)
            self.assertIn('unresolved.md', control.read_text())
            proc = subprocess.run([*common, '-o', str(trace), '/usr/bin/python3', '-B', str(GUARD),
                                   'candidate', '--repo', str(self.repo), '--base', 'custom-base',
                                   '--change', str(self.change), '--require-coverage'],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
            observed = trace.read_text()
            self.assertNotIn('unresolved.md', observed)
            self.assertFalse(any('getdents64(' in line and '/repo/policies>' in line
                                 for line in observed.splitlines()))
        plan.write_text(original_plan)
        rule.unlink()
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            code, missing = self.qualified_command(command)
            self.assertEqual(code, 1, missing)
            self.assertNotIn('candidate', missing)

    def test_b21_r1_actual_spec_without_rule_is_bound_all_phases(self) -> None:
        self.coverage_fixture()
        spec = self.change / 'specs/example/spec.md'
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}],
                 'required_inputs': ['openspec/changes/example/specs/example/spec.md'],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        for command in ('planning', 'preflight', 'candidate'):
            code, result = self.qualified_command(command)
            self.assertEqual(code, 0, result)
        self.verdict(result['candidate'])
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)
        spec.write_text('updated spec content\n')
        code, stale = self.qualified_command('verify')
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'stale_candidate')
        spec.unlink()
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            code, missing = self.qualified_command(command)
            self.assertEqual(code, 1, missing)
            self.assertNotIn('candidate', missing)

    def test_b21_r1_planning_without_rule_or_repo_does_not_need_specs(self) -> None:
        self.coverage_fixture()
        (self.change / 'specs/example/spec.md').unlink()
        proc = subprocess.run(['/usr/bin/python3', str(GUARD), 'planning', '--change', str(self.change),
                               '--require-coverage'], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(cast(dict[str, object], guard_result(proc.stdout)['coverage'])['state'], 'planned')

    def test_b21_r1_legacy_rule_loader_retains_repeated_read_behavior(self) -> None:
        self.coverage_fixture()
        source = self.repo / 'policies/limits.md'
        source.parent.mkdir()
        source.write_text('first\n')
        script = '''import pathlib, sys
sys.path.insert(0, sys.argv[1])
import bridge_guard as guard
repo, change = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
load = guard.rule_loader(repo, change, {})
first = load('policies/limits.md')
(repo / 'policies/limits.md').write_text('second\\n')
second = load('policies/limits.md')
assert (first, second) == (b'first\\n', b'second\\n'), (first, second)
'''
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD.parent),
                               str(self.repo), str(self.change)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_b21_r1_crlf_auto_detection_checks_repository_before_git(self) -> None:
        self.coverage_fixture()
        plan = self.change / 'plan.md'
        text = '```md\nexample\n```\n' + plan.read_text()
        self.git('config', 'remote.origin.promisor', 'true')
        for newline in ('\n', '\r\n'):
            with self.subTest(newline=repr(newline)):
                plan.write_bytes(text.replace('\n', newline).encode())
                for required in (False, True):
                    args = ['/usr/bin/python3', str(GUARD), 'candidate', '--repo', str(self.repo),
                            '--base', 'custom-base', '--change', str(self.change)]
                    if required:
                        args.append('--require-coverage')
                    proc = subprocess.run(args, capture_output=True, text=True)
                    self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
                    result = guard_result(proc.stdout)
                    self.assertEqual(result['code'], 'coverage_indeterminate')
                    self.assertEqual(cast(dict[str, object], result['coverage'])['uncertainties'], {
                        'observed': 1, 'details': [{'reason': 'repository_not_local'}], 'truncated': False})
                    self.assertNotIn('candidate', result)

    def test_b21_r1_missing_write_task_blocks_whole_denominator(self) -> None:
        self.coverage_fixture()
        plan = self.change / 'plan.md'
        coverage = '## Candidate coverage\n' + plan.read_text().split('## Candidate coverage\n', 1)[1]
        plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt')
                        + microcontract('1.2', writes='outside/unowned.txt') + '\n' + coverage)
        (self.change / 'tasks.md').write_text('- [x] 1.1 First\n- [ ] 1.2 Second\n')
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertNotIn('candidate', result)
        self.assertNotIn('outside/unowned.txt', json.dumps(result))

    def test_b21_r1_omission_does_not_hide_unowned_addition(self) -> None:
        self.coverage_fixture()
        (self.repo / 'src/unowned.txt').write_text('unreconciled\n')
        paths = ['src/a.txt', 'src/unowned.txt', 'src/missing.txt']
        outputs = [{'path': path, 'state': 'present'} for path in paths]
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': outputs, 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes=', '.join(paths))
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': outputs}))
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        coverage = cast(dict[str, object], result['coverage'])
        omissions = cast(dict[str, object], coverage['omissions'])
        uncertainties = cast(dict[str, object], coverage['uncertainties'])
        self.assertEqual(omissions['details'], [{'reason': 'expected_present', 'path': 'src/missing.txt'}])
        self.assertGreater(cast(int, uncertainties['observed']), 0)
        self.assertNotIn('candidate', result)

    @unittest.skipUnless(Path('/usr/bin/strace').exists(), 'strace unavailable')
    def test_b21_r1_file_boundary_directory_rejected_before_inventory_git(self) -> None:
        self.coverage_fixture()
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'file'}], 'required_inputs': [],
                 'outputs': [{'path': 'src', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src', 'state': 'present'}]}))
        trace = Path(self.tmp.name) / 'invalid-boundary.trace'
        proc = subprocess.run(['/usr/bin/strace', '-f', '-s', '4096', '-e', 'trace=execve',
                               '-o', str(trace), '/usr/bin/python3', '-B', str(GUARD), 'candidate',
                               '--repo', str(self.repo), '--base', 'custom-base',
                               '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
        self.assertEqual(guard_result(proc.stdout)['code'], 'coverage_indeterminate')
        self.assertNotIn('"ls-files"', trace.read_text())

    def test_b21_r1_missing_file_boundary_does_not_inventory_index_descendants(self) -> None:
        path = self.coverage_fixture()
        path.unlink()
        path.parent.rmdir()
        self.assertEqual(self.git('ls-files', '--stage', '--', ':(top,literal)src',
                                  ':(top,exclude,glob)src/**'), '')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'file'}], 'required_inputs': [],
                 'outputs': [{'path': 'src', 'state': 'absent'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src', 'state': 'absent'}]}))
        code, result = self.qualified_command('preflight')
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        self.assertNotIn('src/a.txt', json.dumps(result))

    def test_b21_r1_historical_symlink_mode_is_reported(self) -> None:
        path = self.coverage_fixture()
        path.unlink()
        path.symlink_to('unused-target')
        self.git('add', 'src/a.txt')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'symlink baseline'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        code, linked = self.qualified_candidate()
        self.assertEqual(code, 1, linked)
        self.assertEqual(linked['code'], 'coverage_indeterminate')
        path.unlink()
        path.write_text('regular replacement\n')
        path.chmod(0o644)
        self.git('add', 'src/a.txt')
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        evidence = cast(list[dict[str, object]], cast(dict[str, object], result['coverage'])['paths'])[0]
        self.assertEqual(evidence.get('base_mode'), '120000')
        self.assertEqual(evidence.get('head_mode'), '120000')
        self.assertEqual(evidence.get('index_mode'), '100644')
        self.assertEqual(evidence.get('mode'), '100644')

    def test_b21_r1_missing_required_readonly_input_is_a_known_omission(self) -> None:
        self.coverage_fixture()
        reference = self.repo / 'src/input.txt'
        reference.write_text('required input\n')
        self.git('add', 'src/input.txt')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'readonly fixture'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        reference.unlink()
        plan = self.change / 'plan.md'
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': ['src/input.txt'],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt')
                        + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}, {'path': 'src/input.txt', 'state': 'present'}]}))
        for command in ('preflight', 'candidate'):
            code, result = self.qualified_command(command)
            self.assertEqual(code, 1, result)
            self.assertEqual(result['code'], 'coverage_incomplete')
            omissions = cast(dict[str, object], cast(dict[str, object], result['coverage'])['omissions'])
            self.assertEqual(omissions['details'], [{'reason': 'expected_present', 'path': 'src/input.txt'}])

    def test_b21_r1_canonical_input_needs_no_manifest_duplicate(self) -> None:
        self.coverage_fixture()
        plan = self.change / 'plan.md'
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}],
                 'required_inputs': ['openspec/changes/example/proposal.md'],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt')
                        + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, planned = self.qualified_command('planning')
        self.assertEqual(code, 0, planned)
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')

    def test_b21_r1_characterization_allows_readonly_input_not_write_claim(self) -> None:
        self.coverage_fixture()
        target = self.repo / 'tests/test_case.py'
        target.parent.mkdir()
        target.write_text('def test_case(): pass\n')
        self.git('add', 'tests/test_case.py')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'test fixture'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}, {'path': 'tests', 'kind': 'directory'}],
                 'required_inputs': ['src/a.txt'], 'outputs': [{'path': 'tests/test_case.py', 'state': 'present'}],
                 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='tests/test_case.py')
            + '- Test evidence: characterization\n\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}, {'path': 'tests/test_case.py', 'state': 'present'}]}))
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')

    def test_b21_r1_ownership_receipt_binds_index_not_only_worktree(self) -> None:
        path = self.coverage_fixture()
        base = self.git('rev-parse', 'HEAD')
        record = {'path': 'src/a.txt', 'kind': 'ownership', 'evidence_id': 'owner-index-1',
                  'base': base, 'before': 'present',
                  'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'mode': '100644'}
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': [],
                 'dispositions': [record]}]}
        plan = self.change / 'plan.md'
        def save_plan() -> None:
            plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt')
                + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        save_plan()
        path.write_text('staged differing bytes\n')
        self.git('add', 'src/a.txt')
        path.write_text('initial\n')
        code, stale = self.qualified_candidate()
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'coverage_indeterminate')
        record['index_oid'] = self.git('rev-parse', ':src/a.txt')
        record['index_mode'] = '100644'
        save_plan()
        code, reconciled = self.qualified_candidate()
        self.assertEqual(code, 0, reconciled)
        self.assertEqual(cast(dict[str, object], reconciled['coverage'])['state'], 'complete')

    def test_b21_r1_success_reports_scoped_basis_and_exclusion(self) -> None:
        self.coverage_fixture()
        unrelated = self.repo / 'src/unrelated.txt'
        unrelated.write_text('excluded private contents\n')
        base = self.git('rev-parse', 'HEAD')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': [{'path': 'src/unrelated.txt', 'reason': 'separate owner'}],
                 'dispositions': [{'path': 'src/unrelated.txt', 'kind': 'excluded',
                      'evidence_id': 'owner-exclusion-1', 'base': base, 'before': 'absent',
                      'sha256': None, 'mode': '100644'}]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage.get('base'), base)
        self.assertEqual(coverage.get('exclusions'), ['src/unrelated.txt'])
        self.assertEqual(coverage.get('dispositions'), [{'path': 'src/unrelated.txt', 'kind': 'excluded',
                                                           'base': base, 'evidence_id': 'owner-exclusion-1',
                                                           'before': 'absent'}])
        self.assertNotIn('excluded private contents', json.dumps(coverage))

    def test_b21_01_scoped_coverage(self) -> None:
        """An omitted in-scope change fails qualification; legacy stays readable."""
        self.artifacts()
        source = self.repo / 'src'
        source.mkdir()
        (source / 'a.txt').write_text('a\n')
        (source / 'a.txt').chmod(0o644)
        (source / 'b.txt').write_text('b\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}]}))
        legacy_code, legacy = self.run_guard('candidate')
        self.assertEqual(legacy_code, 0, legacy)
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}],
                 'required_inputs': [], 'outputs': [
                     {'path': 'src/a.txt', 'state': 'present'},
                     {'path': 'src/b.txt', 'state': 'present'}], 'exclusions': [],
                 'dispositions': [{'path': 'src/a.txt', 'kind': 'addition',
                    'evidence_id': 'owner-a', 'base': self.git('rev-parse', 'HEAD'),
                    'before': 'absent', 'sha256': hashlib.sha256(b'a\n').hexdigest(), 'mode': '100644'}]}]}
        (self.change / 'plan.md').write_text(
            MARKER + microcontract('1.1', writes='src/a.txt, src/b.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        proc = subprocess.run(['/usr/bin/python3', str(GUARD), 'candidate', '--repo', str(self.repo),
                               '--base', 'custom-base', '--change', str(self.change)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        result = guard_result(proc.stdout)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage['state'], 'indeterminate')
        omissions = cast(dict[str, object], coverage['omissions'])
        self.assertIn({'reason': 'omitted', 'path': 'src/b.txt'}, omissions['details'])
        self.assertGreater(cast(int, cast(dict[str, object], coverage['uncertainties'])['observed']), 0)
        self.assertNotIn('candidate', result)

    def test_b21_01_require_coverage_rejects_legacy(self) -> None:
        self.artifacts()
        proc = subprocess.run(['/usr/bin/python3', str(GUARD), 'candidate', '--repo', str(self.repo),
                               '--base', 'custom-base', '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(guard_result(proc.stdout)['code'], 'invalid_input')

    def test_b21_06_legacy_wire_does_not_downgrade_required_coverage(self) -> None:
        self.artifacts()
        code, legacy = self.run_guard('candidate')
        self.assertEqual(code, 0, legacy)
        self.verdict(legacy['candidate'])  # Synthetic evidence is only a fixture control.
        code, verified = self.run_guard('verify')
        self.assertEqual(code, 0, verified)
        code, preflight = self.run_guard('preflight')
        self.assertEqual(code, 0, preflight)
        self.assertEqual(preflight['projection_mode'], 'legacy_unqualified')
        self.assertNotIn('projection_snapshot', preflight)
        for command in ('preflight', 'candidate', 'verify'):
            with self.subTest(command=command):
                code, result = self.qualified_command(command)
                self.assertEqual(code, 1, result)
                self.assertNotIn('candidate', result)
                self.assertNotEqual(result.get('projection_mode'), 'legacy_unqualified')
        dag = subprocess.run(['/usr/bin/python3', '-B', str(GUARD.parent / 'task_dag.py'),
                              '--change', str(self.change)], capture_output=True, text=True)
        self.assertEqual(dag.returncode, 0, dag.stderr)
        self.assertIn('1.1', dag.stdout)
        for declaration in ('{"version":2,"slices":[]}', '{invalid json}'):
            with self.subTest(declaration=declaration):
                (self.change / 'plan.md').write_text(
                    MARKER + microcontract('1.1', writes='implementation.py')
                    + '\n## Candidate coverage\n```json\n' + declaration + '\n```\n')
                code, result = self.run_guard('preflight')
                self.assertEqual(code, 1, result)
                self.assertNotEqual(result.get('projection_mode'), 'legacy_unqualified')
                self.assertNotIn('candidate', result)

    def test_b21_06_candidate_cycle(self) -> None:
        path = self.coverage_fixture()
        code, candidate = self.qualified_candidate()
        self.assertEqual(code, 0, candidate)
        digest = candidate['candidate']
        self.verdict(digest)  # Not an acceptance verdict for the fork.
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)
        (self.change / 'retrospective.md').write_text('fixture retrospective\n')
        code, after = self.qualified_command('candidate')
        self.assertEqual(code, 0, after)
        self.assertEqual(after['candidate'], digest)
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)
        path.write_text('changed relevant input\n')
        code, stale = self.qualified_command('verify')
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'stale_candidate')

    def test_b21_final_wave1_mode_of_canonical_input_outside_inventory(self) -> None:
        self.coverage_fixture()
        proposal = self.change / 'proposal.md'
        proposal.chmod(0o600)
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}],
                 'required_inputs': [proposal.relative_to(self.repo).as_posix()],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        manifest = (self.change / 'candidate-manifest.json').read_bytes()
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        original = proposal.read_bytes()
        proposal.chmod(0o700)
        code, executable = self.qualified_candidate()
        self.assertEqual(code, 0, executable)
        self.assertEqual(proposal.read_bytes(), original)
        self.assertEqual((executable['base'], executable['head']), (initial['base'], initial['head']))
        with self.subTest(change='mode only'):
            self.assertNotEqual(executable['candidate'], initial['candidate'])
        proposal.chmod(0o600)
        proposal.write_bytes(original + b'changed canonical bytes\n')
        code, changed = self.qualified_candidate()
        self.assertEqual(code, 0, changed)
        self.assertEqual((changed['base'], changed['head']), (initial['base'], initial['head']))
        with self.subTest(change='bytes only'):
            self.assertNotEqual(changed['candidate'], initial['candidate'])
        self.assertEqual((self.change / 'candidate-manifest.json').read_bytes(), manifest)

    def test_b21_final_wave1_explicitly_excluded_retrospective_cycle(self) -> None:
        self.coverage_fixture()
        report = self.change / 'retrospective.md'
        report_path = report.relative_to(self.repo).as_posix()
        other_path = 'src/retrospective.md'
        base = self.git('rev-parse', 'HEAD')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}, {'path': report_path, 'kind': 'file'}],
                 'required_inputs': [], 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': [{'path': path, 'reason': 'excluded fixture file'}
                                for path in (report_path, other_path)],
                 'dispositions': [{'path': path, 'kind': 'excluded', 'evidence_id': 'fixture-owner',
                                   'base': base, 'before': 'absent', 'sha256': None, 'mode': None}
                                  for path in (report_path, other_path)]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        self.assertEqual(cast(dict[str, object], initial['coverage'])['state'], 'complete')
        self.verdict(initial['candidate'])  # Fixture evidence; never a fork acceptance verdict.
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)

        report.write_text('fixture retrospective\n')
        for command in ('candidate', 'verify'):
            with self.subTest(command=command):
                code, after = self.qualified_command(command)
                self.assertEqual(code, 0, after)
                self.assertEqual(cast(dict[str, object], after['coverage'])['state'], 'complete')
                self.assertEqual(after['candidate'], initial['candidate'])
        report.unlink()

        other = self.repo / other_path
        other.write_text('unreconciled creation in an ordinary exclusion\n')
        self.assert_unqualified_excluded_file()
        other.unlink()
        report.symlink_to(self.repo / 'src/a.txt')
        self.assert_unqualified_excluded_file()
        report.unlink()
        report.mkdir()
        self.assert_unqualified_excluded_file()
        report.rmdir()
        report.write_text('staged creation is not the worktree-only report\n')
        self.git('add', report_path)
        self.assert_unqualified_excluded_file()

    def assert_unqualified_excluded_file(self) -> None:
        code, result = self.qualified_candidate()
        self.assertEqual((code, result.get('code')), (1, 'coverage_indeterminate'), result)
        self.assertNotIn('candidate', result)

    def test_b21_final_wave2_retrospective_file_boundary(self) -> None:
        self.assert_retrospective_boundary('file')

    def test_b21_final_wave2_retrospective_directory_boundary(self) -> None:
        self.assert_retrospective_boundary('directory')

    def assert_retrospective_boundary(self, boundary: Literal['file', 'directory']) -> None:
        self.coverage_fixture()
        report = self.change / 'retrospective.md'
        change_path = self.change.relative_to(self.repo).as_posix()
        report_path = report.relative_to(self.repo).as_posix()
        canonical_inputs: list[str] = []
        reports = [report_path, 'src/retrospective.md', 'src/notes.md']
        if boundary == 'directory':
            canonical_inputs = [f'{change_path}/{name}' for name in (
                'brainstorm.md', 'proposal.md', 'design.md', 'plan.md', 'tasks.md', 'specs/example/spec.md')]
            self.git('add', *canonical_inputs)
            subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                            '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'canonical inputs'],
                           check=True, capture_output=True,
                           env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                                'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                                'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                                'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        base = self.git('rev-parse', 'HEAD')
        evidence_paths = ['candidate-manifest.json', 'evidence.json', 'verify.md'] if canonical_inputs else []
        for name in evidence_paths:
            path = self.change / name
            if not path.exists():
                path.write_text('fixture placeholder\n')
            path.chmod(0o644)
        stable_exclusions = [f'{change_path}/{name}' for name in evidence_paths]
        exclusions = [{'path': path, 'reason': 'excluded fixture file'} for path in reports + stable_exclusions]
        dispositions = [{'path': path, 'kind': 'excluded', 'evidence_id': 'fixture-owner',
                         'base': base, 'before': 'absent', 'sha256': None,
                         'mode': '100644' if path in stable_exclusions else None}
                        for path in reports + stable_exclusions]
        boundary_path = report_path if boundary == 'file' else change_path
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}, {'path': boundary_path, 'kind': boundary}],
                 'required_inputs': canonical_inputs, 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': exclusions, 'dispositions': dispositions}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        digest = initial['candidate']
        self.verdict(digest)  # Used only by this disposable test of the Verify command.

        def check(case: str, *, qualified: bool) -> None:
            for command in ('candidate', 'verify'):
                with self.subTest(case=case, boundary=boundary, command=command):
                    exit_code, result = self.qualified_command(command)
                    if qualified:
                        self.assertEqual(exit_code, 0, result)
                        self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')
                        self.assertEqual(result['candidate'], digest)
                    else:
                        self.assertEqual((exit_code, result.get('code')), (1, 'coverage_indeterminate'), result)
                        self.assertNotIn('candidate', result)

        check('absent', qualified=True)
        report.write_text('fixture retrospective\n')
        self.assertEqual(self.git('ls-files', '--stage', '--', report_path), '')
        check('worktree only', qualified=True)
        self.git('add', '-N', '--', report_path)
        self.assertTrue(self.git('ls-files', '--stage', '--', report_path))
        self.assertEqual(self.git('diff', '--cached', '--name-only', '--', report_path), '')
        check('intent to add', qualified=False)
        self.git('add', '--', report_path)
        self.assertEqual(self.git('diff', '--cached', '--name-only', '--', report_path), report_path)
        check('staged', qualified=False)
        self.git('rm', '--cached', '--', report_path)
        report.unlink()

        report.symlink_to(self.repo / 'src/a.txt')
        check('symlink', qualified=False)
        report.unlink()
        report.mkdir()
        check('directory at report path', qualified=False)
        report.rmdir()
        for path, label in (('src/retrospective.md', 'homonym'), ('src/notes.md', 'ordinary exclusion'),
                            ('src/unowned.md', 'in-scope drift')):
            changed = self.repo / path
            changed.write_text('fixture change\n')
            check(label, qualified=False)
            changed.unlink()
        check('baseline restored', qualified=True)

    def test_b21_06_schema_route_matches_producer_receipts(self) -> None:
        """Pin documented routing against real receipts, not a consumer implementation."""
        schema = ' '.join((GUARD.parent.parent / 'schema.yaml').read_text().split())
        self.assertIn('Only a successful unmarked legacy preflight with no 2.1 requirement', schema)
        self.assertIn('projection_mode legacy_unqualified permits task_dag.py', schema)
        self.assertIn('Never fall back after guard or projection failure', schema)
        self.assertIn('adding --require-coverage for 2.1', schema)
        self.coverage_fixture()
        qualified_plan = (self.change / 'plan.md').read_text()
        (self.change / 'plan.md').write_text('## Task 1.1\nPlan implementation\n')
        code, legacy = self.run_guard('preflight')
        self.assertEqual(code, 0, legacy)
        self.assertEqual(legacy['projection_mode'], 'legacy_unqualified')
        self.assertNotIn('projection_snapshot', legacy)
        code, required = self.qualified_command('preflight')
        self.assertEqual(code, 1, required)
        self.assertNotEqual(required.get('projection_mode'), 'legacy_unqualified')

        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='implementation.py'))
        code, marked = self.run_guard('preflight')
        self.assertEqual(code, 0, marked)
        self.assertEqual(marked['projection_mode'], 'marked')
        self.assertNotIn('coverage', marked)
        code, required = self.qualified_command('preflight')
        self.assertEqual((code, required['code']), (1, 'invalid_input'))

        (self.change / 'plan.md').write_text(qualified_plan)
        code, qualified = self.qualified_command('preflight')
        self.assertEqual(code, 0, qualified)
        self.assertEqual(qualified['projection_mode'], 'marked')
        self.assertEqual(cast(dict[str, object], qualified['coverage'])['state'], 'planned')
        snapshot = cast(dict[str, str], qualified['projection_snapshot'])['id']
        cmd = ['/usr/bin/python3', '-B', str(GUARD), 'project', '--phase', 'preflight',
               '--repo', str(self.repo), '--base', 'custom-base', '--change', str(self.change),
               '--require-coverage', '--snapshot', snapshot, '--format', 'json']
        failed = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 1, failed.stdout)
        failed_receipt = guard_result(failed.stdout)
        self.assertEqual(failed_receipt['code'], 'holds_indeterminate')
        self.assertNotIn('front', failed_receipt)
        self.assertNotIn('projection_mode', failed_receipt)
        confirmed = subprocess.run(cmd + ['--holds-for', snapshot], capture_output=True, text=True)
        self.assertEqual(confirmed.returncode, 0, confirmed.stdout)
        self.assertIn('front', guard_result(confirmed.stdout))

    def coverage_fixture(self) -> Path:
        self.artifacts()
        source = self.repo / 'src'
        source.mkdir()
        path = source / 'a.txt'
        path.write_text('initial\n')
        self.git('add', 'src/a.txt')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}]}))
        return path

    def qualified_candidate(self) -> tuple[int, GuardResult]:
        return self.qualified_command('candidate')

    def exclusion_disposition(self) -> dict[str, str | None]:
        return {'path': 'src/a.txt', 'kind': 'excluded', 'evidence_id': 'owner-exclusion-a',
                'base': self.git('rev-parse', 'HEAD'), 'before': 'present',
                'sha256': None, 'mode': '100644'}

    def qualified_command(self, command: str) -> tuple[int, GuardResult]:
        proc = subprocess.run(['/usr/bin/python3', str(GUARD), command, '--repo', str(self.repo),
                               '--base', 'custom-base', '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertTrue(proc.stdout, proc.stderr)
        return proc.returncode, guard_result(proc.stdout)

    def test_b21_01_complete_coverage(self) -> None:
        self.coverage_fixture()
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')

    def test_b21_01_index_delta_is_not_erased_by_worktree_restore(self) -> None:
        path = self.coverage_fixture()
        code, before = self.qualified_candidate()
        self.assertEqual(code, 0, before)
        path.write_text('index edit\n')
        self.git('add', 'src/a.txt')
        path.write_text('initial\n')
        code, after = self.qualified_candidate()
        self.assertEqual(code, 0, after)
        self.assertNotEqual(before['candidate'], after['candidate'])

    def test_b21_01_unchanged_readonly_input_is_bound(self) -> None:
        self.coverage_fixture()
        path = self.repo / 'src/input.txt'
        path.write_text('reference\n')
        self.git('add', 'src/input.txt')
        subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=Test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'input'],
                       check=True, capture_output=True,
                       env={'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent',
                            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00',
                            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'})
        plan = (self.change / 'plan.md').read_text()
        before, raw = plan.split('```json\n', 1)
        data, suffix = raw.split('\n```', 1)
        scope = json.loads(data)
        scope['slices'][0]['required_inputs'] = ['src/input.txt']
        (self.change / 'plan.md').write_text(before + '```json\n' + json.dumps(scope) + '\n```' + suffix)
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}, {'path': 'src/input.txt', 'state': 'present'}]}))
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        self.verdict(initial['candidate'])
        path.write_text('changed reference\n')
        code, changed = self.qualified_candidate()
        self.assertEqual(code, 0, changed)
        self.assertNotEqual(initial['candidate'], changed['candidate'])
        code, stale = self.qualified_command('verify')
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'stale_candidate')

    def test_b21_01_type_and_mode_identity(self) -> None:
        import os
        path = self.coverage_fixture()
        self.git('config', 'core.fileMode', 'false')
        path.chmod(0o644)
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        self.verdict(initial['candidate'])
        path.chmod(0o755)
        code, changed = self.qualified_candidate()
        self.assertEqual(code, 0, changed)
        self.assertNotEqual(initial['candidate'], changed['candidate'])
        code, stale = self.qualified_command('verify')
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'stale_candidate')
        self.verdict(changed['candidate'])
        code, verified = self.qualified_command('verify')
        self.assertEqual(code, 0, verified)
        path.unlink()
        os.mkfifo(path)
        code, special = self.qualified_candidate()
        self.assertEqual(code, 1, special)
        self.assertEqual(special['code'], 'coverage_indeterminate')
        self.assertNotIn('candidate', special)

    def test_b21_01_safe_per_path_evidence_binds_modes(self) -> None:
        path = self.coverage_fixture()
        path.chmod(0o644)
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage['paths'], [{'path': 'src/a.txt', 'state': 'present',
                                              'mode': '100644', 'index_mode': '100644',
                                              'base_mode': '100644', 'head_mode': '100644'}])
        self.assertNotIn('initial', json.dumps(coverage))
        path.chmod(0o755)
        code, result = self.qualified_candidate()
        self.assertEqual(code, 0, result)
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage['paths'], [{'path': 'src/a.txt', 'state': 'present',
                                              'mode': '100755', 'index_mode': '100644',
                                              'base_mode': '100644', 'head_mode': '100644'}])
        self.assertNotIn('initial', json.dumps(coverage))

    def test_b21_01_provisional_vs_incorrect_final_state(self) -> None:
        for state in ('present', 'absent'):
            with self.subTest(state=state):
                self.setUp()
                path = self.coverage_fixture()
                target = 'src/future.txt' if state == 'present' else 'src/a.txt'
                scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                         'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                         'outputs': [{'path': target, 'state': state}], 'exclusions':
                         ([{'path': 'src/a.txt', 'reason': 'separate input'}] if state == 'present' else [])}]}
                if state == 'present':
                    scope['slices'][0]['dispositions'] = [self.exclusion_disposition()]
                (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes=target)
                    + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
                (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
                    {'path': target, 'state': state}]}))
                code, planned = self.qualified_command('preflight')
                self.assertEqual(code, 0, planned)
                self.assertEqual(cast(dict[str, object], planned['coverage'])['state'], 'planned')
                for command in ('candidate', 'verify'):
                    code, result = self.qualified_command(command)
                    self.assertEqual(code, 1, result)
                    self.assertEqual(result['code'], 'coverage_incomplete')
                    category = cast(dict[str, object], cast(dict[str, object], result['coverage'])['omissions'])
                    self.assertEqual(category['details'], [{'reason': 'expected_' + state, 'path': target}])
                    self.assertNotIn('candidate', result)
                if state == 'absent':
                    path.unlink()
                    code, unresolved = self.qualified_command('candidate')
                    self.assertEqual(code, 1, unresolved)
                    self.assertEqual(unresolved['code'], 'coverage_indeterminate')
                    scope['slices'][0]['dispositions'] = [{
                        'path': target, 'kind': 'deletion', 'evidence_id': 'owner-deletion-1',
                        'base': self.git('rev-parse', 'HEAD'), 'before': 'present',
                        'sha256': None, 'mode': None}]
                    (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes=target)
                        + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
                    code, result = self.qualified_command('candidate')
                    self.assertEqual(code, 0, result)
                    self.verdict(result['candidate'])
                    code, verified = self.qualified_command('verify')
                    self.assertEqual(code, 0, verified)

    def test_b21_01_mixed_coverage_failure(self) -> None:
        import os
        path = self.coverage_fixture()
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'},
                             {'path': 'src/future.txt', 'state': 'present'}], 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt, src/future.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/a.txt', 'state': 'present'}, {'path': 'src/future.txt', 'state': 'present'}]}))
        path.unlink()
        os.mkfifo(path)
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        coverage = cast(dict[str, object], result['coverage'])
        self.assertEqual(coverage['state'], 'indeterminate')
        omissions = cast(dict[str, object], coverage['omissions'])
        uncertainties = cast(dict[str, object], coverage['uncertainties'])
        self.assertEqual(omissions['observed'], 1)
        self.assertEqual(omissions['details'], [{'reason': 'expected_present', 'path': 'src/future.txt'}])
        self.assertGreater(cast(int, uncertainties['observed']), 0)
        self.assertNotIn('candidate', result)

    def test_b21_01_ignored_untracked_is_not_silently_qualified(self) -> None:
        self.coverage_fixture()
        (self.repo / '.git/info/exclude').write_text('src/new.txt\n')
        (self.repo / 'src/new.txt').write_text('new ignored output\n')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/new.txt', 'state': 'present'}],
                 'exclusions': [{'path': 'src/a.txt', 'reason': 'separate input'}],
                 'dispositions': [self.exclusion_disposition()]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/new.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/new.txt', 'state': 'present'}]}))
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        self.assertNotIn('candidate', result)

    def test_b21_01_addition_with_bound_owner_disposition(self) -> None:
        for ignored in (False, True):
            with self.subTest(ignored=ignored):
                self.setUp()
                self.coverage_fixture()
                if ignored:
                    (self.repo / '.git/info/exclude').write_text('src/new.txt\n')
                new = self.repo / 'src/new.txt'
                disposition = {'path': 'src/new.txt', 'kind': 'addition',
                               'evidence_id': 'owner-addition-1', 'base': self.git('rev-parse', 'HEAD'),
                               'before': 'absent', 'sha256': None, 'mode': None}
                scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                         'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                         'outputs': [{'path': 'src/new.txt', 'state': 'present'}],
                         'exclusions': [{'path': 'src/a.txt', 'reason': 'separate input'}],
                         'dispositions': [disposition, self.exclusion_disposition()]}]}
                plan = self.change / 'plan.md'
                def save_plan() -> None:
                    plan.write_text(MARKER + microcontract('1.1', writes='src/new.txt')
                        + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
                save_plan()
                (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
                    {'path': 'src/new.txt', 'state': 'present'}]}))
                code, result = self.qualified_command('preflight')
                self.assertEqual(code, 0, result)
                self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'planned')
                new.write_bytes(b'authorized new output\n')
                new.chmod(0o644)
                disposition['sha256'] = hashlib.sha256(new.read_bytes()).hexdigest()
                disposition['mode'] = '100644'
                save_plan()
                code, result = self.qualified_candidate()
                self.assertEqual(code, 0, result)
                self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')
                new.write_bytes(b'drifted output\n')
                code, result = self.qualified_candidate()
                self.assertEqual(code, 1, result)
                self.assertEqual(result['code'], 'coverage_indeterminate')
                self.assertNotIn('candidate', result)

    def test_b21_01_owner_bound_rename_sides(self) -> None:
        for kind in ('rename_within', 'rename_in', 'rename_out'):
            with self.subTest(kind=kind):
                self.setUp()
                old = self.coverage_fixture()
                new = self.repo / 'src/new.txt'
                if kind == 'rename_within':
                    old.rename(new)
                elif kind == 'rename_in':
                    new.write_bytes(b'owner recorded incoming\n')
                else:
                    old.unlink()
                if new.exists():
                    new.chmod(0o644)
                outgoing = kind != 'rename_in'
                incoming = kind != 'rename_out'
                outputs = ([{'path': 'src/a.txt', 'state': 'absent'}] if outgoing else []) + (
                    [{'path': 'src/new.txt', 'state': 'present'}] if incoming else [])
                task_paths = ', '.join(item['path'] for item in outputs)
                exclusions = [] if outgoing else [{'path': 'src/a.txt', 'reason': 'separate input'}]
                scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                         'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                         'outputs': outputs, 'exclusions': exclusions}]}
                plan = self.change / 'plan.md'
                def save_plan() -> None:
                    plan.write_text(MARKER + microcontract('1.1', writes=task_paths)
                        + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
                save_plan()
                (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': outputs}))
                code, result = self.qualified_candidate()
                self.assertEqual(code, 1, result)
                self.assertEqual(result['code'], 'coverage_indeterminate')
                disposition = {'path': 'src/a.txt' if outgoing else 'src/new.txt', 'kind': kind,
                               'evidence_id': 'owner-rename-1', 'base': self.git('rev-parse', 'HEAD'),
                               'before': 'present' if outgoing else 'absent',
                               'sha256': hashlib.sha256(new.read_bytes()).hexdigest() if incoming else None,
                               'mode': '100644' if incoming else None}
                if kind == 'rename_within':
                    disposition['other_path'] = 'src/new.txt'
                scope['slices'][0]['dispositions'] = ([disposition] if outgoing else
                                                        [disposition, self.exclusion_disposition()])
                save_plan()
                code, result = self.qualified_candidate()
                self.assertEqual(code, 0, result)
                self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'complete')
                actual_base = disposition['base']
                disposition['base'] = '0' * 40
                save_plan()
                code, stale = self.qualified_candidate()
                self.assertEqual(code, 1, stale)
                self.assertEqual(stale['code'], 'coverage_indeterminate')
                disposition['base'] = actual_base
                scope['slices'][0]['dispositions'] = [disposition, disposition]
                save_plan()
                code, duplicate = self.qualified_candidate()
                self.assertEqual(code, 1, duplicate)
                self.assertEqual(duplicate['code'], 'invalid_input')
                scope['slices'][0]['dispositions'] = ([disposition] if outgoing else
                                                        [disposition, self.exclusion_disposition()])
                if kind != 'rename_within':
                    disposition['external_path'] = 'outside/source.txt'
                    save_plan()
                    code, result = self.qualified_candidate()
                    self.assertEqual(code, 1, result)
                    self.assertEqual(result['code'], 'invalid_input')

    def test_b21_01_exclusion_and_unknown_ownership(self) -> None:
        self.coverage_fixture()
        unrelated = self.repo / 'src/unrelated.txt'
        unrelated.write_text('separate work A\n')
        code, unknown = self.qualified_candidate()
        self.assertEqual(code, 1, unknown)
        self.assertEqual(unknown['code'], 'coverage_indeterminate')
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}],
                 'exclusions': [{'path': 'src/unrelated.txt', 'reason': 'separately owned'}]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, unresolved = self.qualified_candidate()
        self.assertEqual(code, 1, unresolved)
        self.assertEqual(unresolved['code'], 'coverage_indeterminate')
        scope['slices'][0]['dispositions'] = [{
            'path': 'src/unrelated.txt', 'kind': 'excluded', 'evidence_id': 'owner-exclusion-1',
            'base': self.git('rev-parse', 'HEAD'), 'before': 'absent',
            'sha256': None, 'mode': '100644'}]
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        code, initial = self.qualified_candidate()
        self.assertEqual(code, 0, initial)
        unrelated.write_text('separate work B\n')
        code, changed = self.qualified_candidate()
        self.assertEqual(code, 0, changed)
        self.assertEqual(initial['candidate'], changed['candidate'])
        unrelated.chmod(0o755)
        code, stale = self.qualified_candidate()
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'coverage_indeterminate')

    def test_b21_01_ownership_requires_bound_local_evidence(self) -> None:
        path = self.coverage_fixture()
        record = {'path': 'src/a.txt', 'kind': 'ownership', 'evidence_id': 'owner-proof-1',
                  'base': self.git('rev-parse', 'HEAD'), 'before': 'present',
                  'sha256': None, 'mode': None}
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/a.txt', 'state': 'present'}], 'exclusions': [],
                 'dispositions': [record]}]}
        plan = self.change / 'plan.md'
        def save_plan() -> None:
            plan.write_text(MARKER + microcontract('1.1', writes='src/a.txt')
                + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        save_plan()
        code, unbound = self.qualified_candidate()
        self.assertEqual(code, 1, unbound)
        self.assertEqual(unbound['code'], 'coverage_indeterminate')
        record['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        record['mode'] = '100644'
        record['index_oid'] = self.git('rev-parse', ':src/a.txt')
        record['index_mode'] = '100644'
        save_plan()
        code, bound = self.qualified_candidate()
        self.assertEqual(code, 0, bound)
        path.write_text('changed after owner confirmation\n')
        code, stale = self.qualified_candidate()
        self.assertEqual(code, 1, stale)
        self.assertEqual(stale['code'], 'coverage_indeterminate')

    def test_b21_01_mixed_coverage_failure_truncation(self) -> None:
        import os
        original = self.coverage_fixture()
        missing = [f'src/missing-{i}.txt' for i in range(20)]
        paths = ['src/a.txt', *missing]
        outputs = [{'path': path, 'state': 'present'} for path in paths]
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': outputs, 'exclusions': []}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes=', '.join(paths))
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': outputs}))
        original.unlink()
        os.mkfifo(original)
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        coverage = cast(dict[str, object], result['coverage'])
        omissions = cast(dict[str, object], coverage['omissions'])
        uncertainties = cast(dict[str, object], coverage['uncertainties'])
        self.assertEqual(omissions['observed'], 20)
        self.assertEqual(len(cast(list[object], omissions['details'])), 16)
        self.assertEqual(omissions['truncated'], True)
        self.assertGreater(cast(int, uncertainties['observed']), 0)
        self.assertNotIn('candidate', result)

    def test_b21_01_git_inventory_disables_lazy_fetch(self) -> None:
        script = '''import pathlib, sys
sys.path.insert(0, sys.argv[1])
import candidate_coverage as coverage
import bridge_guard as guard
original = coverage.subprocess.Popen
def checked(*args, **kwargs):
    env = kwargs['env']
    assert env.get('GIT_NO_LAZY_FETCH') == '1', 'lazy fetching must be disabled'
    assert env.get('GIT_TERMINAL_PROMPT') == '0', 'credential prompting must be disabled'
    assert env.get('GIT_ALLOW_PROTOCOL') == '', 'all Git protocols must be denied'
    return original(*args, **kwargs)
coverage.subprocess.Popen = checked
assert coverage._git(pathlib.Path(sys.argv[2]), ['rev-parse', 'HEAD'])
assert guard.git(pathlib.Path(sys.argv[2]), 'rev-parse', 'HEAD')
'''
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD.parent), str(self.repo)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_b21_01_promisor_repository_is_not_queried_for_candidate(self) -> None:
        self.coverage_fixture()
        self.git('config', 'remote.origin.promisor', 'true')
        code, result = self.qualified_candidate()
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'coverage_indeterminate')
        self.assertNotIn('candidate', result)
        code, planning = self.qualified_command('planning')
        self.assertEqual(code, 1, planning)
        self.assertEqual(planning['code'], 'coverage_indeterminate')

    @unittest.skipUnless(Path('/usr/bin/strace').exists(), 'strace unavailable')
    def test_b21_01_promisor_trace_stops_before_git_object_queries(self) -> None:
        self.coverage_fixture()
        self.git('config', 'remote.origin.promisor', 'true')
        trace = Path(self.tmp.name) / 'promisor.trace'
        proc = subprocess.run(['/usr/bin/strace', '-f', '-yy', '-s', '4096', '-e',
                               'trace=file,execve', '-o', str(trace), '/usr/bin/python3', '-B', str(GUARD),
                               'candidate', '--repo', str(self.repo), '--base', 'custom-base',
                               '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
        self.assertEqual(guard_result(proc.stdout)['code'], 'coverage_indeterminate')
        observed = trace.read_text()
        self.assertNotIn('"rev-parse"', observed)
        self.assertNotIn('"fetch"', observed)
        self.assertNotIn('/objects/', observed)

    def test_b21_01_rejects_external_object_metadata(self) -> None:
        for metadata in ('alternates', 'promisor_pack'):
            with self.subTest(metadata=metadata):
                self.setUp()
                self.coverage_fixture()
                if metadata == 'alternates':
                    (self.repo / '.git/objects/info/alternates').write_text('/outside/objects\n')
                else:
                    (self.repo / '.git/objects/pack/fake.promisor').write_text('')
                code, result = self.qualified_candidate()
                self.assertEqual(code, 1, result)
                self.assertEqual(result['code'], 'coverage_indeterminate')
                self.assertNotIn('candidate', result)

    @unittest.skipUnless(Path('/usr/bin/strace').exists(), 'strace unavailable')
    def test_b21_01_external_git_include_is_refused_before_object_queries(self) -> None:
        self.coverage_fixture()
        sentinel = Path(self.tmp.name) / 'outside-config'
        sentinel.write_text('[user]\n name = sentinel\n')
        self.git('config', 'include.path', str(sentinel))
        trace = Path(self.tmp.name) / 'include.trace'
        control = Path(self.tmp.name) / 'include-control.trace'
        common = ['/usr/bin/strace', '-f', '-yy', '-s', '4096', '-e', 'trace=file,execve']
        negative = subprocess.run([*common, '-o', str(control), '/usr/bin/python3', '-B', '-c',
                                   'import pathlib,sys; pathlib.Path(sys.argv[1]).read_bytes()', str(sentinel)],
                                  capture_output=True, text=True)
        self.assertEqual(negative.returncode, 0, negative.stderr)
        self.assertIn(str(sentinel), control.read_text())
        proc = subprocess.run([*common, '-o', str(trace), '/usr/bin/python3', '-B', str(GUARD),
                               'candidate', '--repo', str(self.repo), '--base', 'custom-base',
                               '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)
        self.assertEqual(guard_result(proc.stdout)['code'], 'coverage_indeterminate')
        observed = trace.read_text()
        self.assertNotIn(str(sentinel), observed)
        self.assertNotIn('"rev-parse"', observed)
        self.assertNotIn('"fetch"', observed)

    def test_b21_01_external_git_attribute_configuration_is_refused(self) -> None:
        for key in ('core.attributesfile', 'core.excludesfile'):
            with self.subTest(key=key):
                self.setUp()
                self.coverage_fixture()
                sentinel = Path(self.tmp.name) / 'outside-git-config'
                sentinel.write_text('synthetic\n')
                self.git('config', key, str(sentinel))
                code, result = self.qualified_candidate()
                self.assertEqual(code, 1, result)
                self.assertEqual(result['code'], 'coverage_indeterminate')

    @unittest.skipUnless(Path('/usr/bin/strace').exists(), 'strace unavailable')
    def test_b21_01_rename_in_trace_has_negative_control(self) -> None:
        self.coverage_fixture()
        (self.repo / '.gitignore').write_text('out-of-scope-ignored-pattern\n')
        (self.repo / '.gitattributes').write_text('out-of-scope-pattern binary\n')
        outside = self.repo / 'outside/sentinel.txt'
        outside.parent.mkdir()
        outside.write_text('outside sentinel\n')
        incoming = self.repo / 'src/new.txt'
        incoming.write_text('authorized internal bytes\n')
        incoming.chmod(0o644)
        scope = {'version': 1, 'slices': [{'id': 'slice-1', 'task_ids': ['1.1'],
                 'inventory': [{'path': 'src', 'kind': 'directory'}], 'required_inputs': [],
                 'outputs': [{'path': 'src/new.txt', 'state': 'present'}],
                 'exclusions': [{'path': 'src/a.txt', 'reason': 'separate input'}],
                 'dispositions': [self.exclusion_disposition(), {
                     'path': 'src/new.txt', 'kind': 'rename_in', 'evidence_id': 'owner-trace-1',
                     'base': self.git('rev-parse', 'HEAD'), 'before': 'absent',
                     'sha256': hashlib.sha256(incoming.read_bytes()).hexdigest(), 'mode': '100644'}]}]}
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/new.txt')
            + '\n## Candidate coverage\n```json\n' + json.dumps(scope) + '\n```\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [
            {'path': 'src/new.txt', 'state': 'present'}]}))
        trace = Path(self.tmp.name) / 'guard.trace'
        control = Path(self.tmp.name) / 'control.trace'
        common = ['/usr/bin/strace', '-f', '-yy', '-e', 'trace=file,getdents64,read,execve']
        negative = subprocess.run([*common, '-o', str(control), '/usr/bin/python3', '-B', '-c',
                                   'import pathlib,sys; pathlib.Path(sys.argv[1]).read_bytes()', str(outside)],
                                  capture_output=True, text=True)
        self.assertEqual(negative.returncode, 0, negative.stderr)
        self.assertIn('outside/sentinel.txt', control.read_text())
        self.assertTrue(any('read(' in line and 'outside/sentinel.txt>' in line
                            for line in control.read_text().splitlines()))
        proc = subprocess.run([*common, '-o', str(trace), '/usr/bin/python3', '-B', str(GUARD),
                               'candidate', '--repo', str(self.repo), '--base', 'custom-base',
                               '--change', str(self.change), '--require-coverage'],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(guard_result(proc.stdout)['status'], 'ok')
        self.assertNotIn('outside/sentinel.txt', trace.read_text())
        self.assertFalse(any('".gitignore"' in line for line in trace.read_text().splitlines()),
                         'guard or Git accessed the out-of-scope root .gitignore')
        self.assertFalse(any('".gitattributes"' in line for line in trace.read_text().splitlines()),
                         'guard or Git accessed the out-of-scope root .gitattributes')
        self.assertFalse(any('read(' in line and '/repo/src/a.txt>' in line
                             for line in trace.read_text().splitlines()),
                         'guard or Git read excluded file bytes')

    def test_b21_01_planning_requires_explicit_coverage(self) -> None:
        self.coverage_fixture()
        code, result = self.qualified_command('planning')
        self.assertEqual(code, 0, result)
        self.assertEqual(cast(dict[str, object], result['coverage'])['state'], 'planned')
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes='src/a.txt'))
        code, result = self.qualified_command('planning')
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'invalid_input')


class BridgeGuardTest(GuardFixture):
    """Exercise the guard CLI across planning, candidates, and evidence checks."""

    def test_b21_02_r1_format_is_project_only_and_required(self) -> None:
        self.artifacts()
        base = ['/usr/bin/python3', '-B', str(GUARD)]
        common = ['--repo', str(self.repo), '--base', 'custom-base', '--change', str(self.change)]
        for phase in ('planning', 'preflight', 'candidate', 'verify'):
            p = subprocess.run(base + [phase] + common + ['--format', 'ascii'], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, (phase, p.stdout, p.stderr))
        p = subprocess.run(base + ['project', '--phase', 'preflight'] + common
                           + ['--snapshot', '0' * 64], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))

    def test_b21_02_r1_planning_snapshot_binds_change_identity(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        other = self.change.parent / 'other'
        other.mkdir()
        for name in ('plan.md', 'tasks.md'):
            (other / name).write_bytes((self.change / name).read_bytes())
        def planning(path: Path) -> dict[str, object]:
            p = subprocess.run(['/usr/bin/python3', '-B', str(GUARD), 'planning', '--change', str(path)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            return json.loads(p.stdout)
        one, two = planning(self.change), planning(other)
        first = cast(dict[str, str], one['projection_snapshot'])['id']
        second = cast(dict[str, str], two['projection_snapshot'])['id']
        self.assertNotEqual(first, second)
        p = subprocess.run(['/usr/bin/python3', '-B', str(GUARD), 'project', '--phase', 'planning',
                            '--change', str(other), '--snapshot', first, '--holds-for', first,
                            '--format', 'json'], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['code']), (1, 'stale_projection_snapshot'))

    def test_b21_02_r1_rule_origins_do_not_collide(self) -> None:
        self.artifacts()
        self.change.joinpath('tasks.md').write_text('- [ ] 2.1 Blocked\n- [ ] 2.2 Ready\n')
        plan = (MARKER + 'Bridge rule contract: 1\n' + microcontract('2.1')
                + 'Rule scenario: BR-LOCAL => AC-LOCAL\nRule scenario: BR-EXT => AC-EXT\n'
                + 'Rule scenario: BR-EXT => AC-REF\nRule readiness: blocked\n' + microcontract('2.2'))
        (self.change / 'plan.md').write_text(plan)
        local = self.change / 'specs/example/spec.md'
        local.write_text('## ADDED Requirements\n### Requirement: Local\nRule: BR-LOCAL\nDecision: proposed\n'
                         '#### Scenario: Local\nScenario ID: AC-LOCAL\n'
                         '### Requirement: Reference\nRule reference: BR-EXT => specs/example/spec.md#limit\n'
                         '#### Scenario: Reference\nScenario ID: AC-REF\n')
        external = self.repo / 'specs/example/spec.md'
        external.parent.mkdir(parents=True)
        external.write_text('### Requirement: External {#limit}\nRule: BR-EXT\nDecision: approved\n'
                            '#### Scenario: External\nScenario ID: AC-EXT\n')
        cmd = ['/usr/bin/python3', '-B', str(GUARD), 'planning', '--repo', str(self.repo), '--change', str(self.change)]
        def receipt() -> dict[str, object]:
            p = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout)
            return json.loads(p.stdout)
        first = receipt()
        self.assertEqual(first['rule_blocked_tasks'], ['2.1'])
        local.write_text(local.read_text().replace('Decision: proposed', 'Decision: blocked'))
        second = receipt()
        self.assertEqual(second['rule_blocked_tasks'], ['2.1'])
        first_snapshot = cast(dict[str, str], first['projection_snapshot'])
        second_snapshot = cast(dict[str, str], second['projection_snapshot'])
        self.assertNotEqual(first_snapshot['rules_sha256'], second_snapshot['rules_sha256'])
        self.assertNotEqual(first_snapshot['id'], second_snapshot['id'])
        def project(snapshot: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(['/usr/bin/python3', '-B', str(GUARD), 'project', '--phase', 'planning',
                                   '--repo', str(self.repo), '--change', str(self.change), '--snapshot', snapshot,
                                   '--holds-for', snapshot, '--format', 'json'], capture_output=True, text=True)
        stale = project(first_snapshot['id'])
        self.assertEqual((stale.returncode, json.loads(stale.stdout)['code']), (1, 'stale_projection_snapshot'))
        self.assertEqual(project(second_snapshot['id']).returncode, 0)
        external.write_text(external.read_text() + '\nClarification.\n')
        third = receipt()
        self.assertNotEqual(second_snapshot['id'], cast(dict[str, str], third['projection_snapshot'])['id'])
        stale = project(second_snapshot['id'])
        self.assertEqual((stale.returncode, json.loads(stale.stdout)['code']), (1, 'stale_projection_snapshot'))

    def test_b21_02_public_hold_confirmation_formats(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [ ] 2.1 First\n- [ ] 2.2 Second\n- [ ] 2.3 Consumer\n')
        plan = (MARKER + 'Bridge rule contract: 1\n' + microcontract('2.1', writes='implementation.py')
                + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: blocked\n'
                + microcontract('2.2', writes='implementation.py')
                + microcontract('2.3', parents='2.1', needs='2.1 => output-2.1'))
        (self.change / 'plan.md').write_text(plan)
        (self.change / 'specs/example/spec.md').write_text(
            '## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
            'Decision: proposed\n#### Scenario: Reject over limit\nScenario ID: AC-OVER\n')
        code, report = self.run_guard('preflight')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['rule_blocked_tasks'], ['2.1'])
        snapshot = cast(dict[str, str], report['projection_snapshot'])['id']
        for fmt in ('ascii', 'mermaid', 'json'):
            with self.subTest(fmt=fmt):
                cmd = ['/usr/bin/python3', str(GUARD), 'project', '--phase', 'preflight',
                       '--repo', str(self.repo), '--base', 'custom-base', '--change', str(self.change),
                       '--snapshot', snapshot, '--format', fmt]
                for extra in ([], ['--hold', '2.1'], ['--holds-for', '0' * 64]):
                    p = subprocess.run(cmd + extra, capture_output=True, text=True)
                    self.assertEqual(p.returncode, 1, p.stdout)
                    self.assertEqual(json.loads(p.stdout)['code'], 'holds_indeterminate')
                p = subprocess.run(cmd + ['--holds-for', snapshot, '--hold', '2.1'], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout)
                if fmt == 'json':
                    wire = json.loads(p.stdout)
                    self.assertEqual(wire['front'], ['2.2'])
                    self.assertEqual(wire['held'], ['2.1', '2.3'])
                    self.assertEqual(wire['dependency_ready'], ['2.1', '2.2'])
                else:
                    self.assertIn('Next front: 2.2', p.stdout)
                    self.assertIn('Held: 2.1, 2.3', p.stdout)
                p = subprocess.run(cmd + ['--holds-for', snapshot], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout)
                self.assertIn('2.2', p.stdout)
                p = subprocess.run(cmd + ['--holds-for', snapshot, '--hold', '2.2'], capture_output=True, text=True)
                self.assertEqual(p.returncode, 0, p.stdout)
                if fmt == 'json':
                    self.assertEqual(json.loads(p.stdout)['front'], [])
                    self.assertEqual(json.loads(p.stdout)['held'], ['2.1', '2.2', '2.3'])
                else:
                    self.assertIn('Next front: none', p.stdout)
                    self.assertIn('Held: 2.1, 2.2, 2.3', p.stdout)
                p = subprocess.run(cmd + ['--holds-for', snapshot, '--hold', '9.9'], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1)
                self.assertEqual(json.loads(p.stdout)['code'], 'invalid_input')
        spec = self.change / 'specs/example/spec.md'
        spec.write_text(spec.read_text().replace('Decision: proposed', 'Decision: blocked'))
        changed_code, changed_report = self.run_guard('preflight')
        self.assertEqual(changed_code, 0, changed_report)
        changed_snapshot = cast(dict[str, str], changed_report['projection_snapshot'])['id']
        self.assertNotEqual(snapshot, changed_snapshot)
        p = subprocess.run(cmd + ['--holds-for', snapshot], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['code']), (1, 'stale_projection_snapshot'))
        fresh = [changed_snapshot if item == snapshot else item for item in cmd]
        p = subprocess.run(fresh + ['--holds-for', changed_snapshot], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['front']), (0, ['2.2']))
        planning = subprocess.run(['/usr/bin/python3', str(GUARD), 'planning', '--change', str(self.change),
                                   '--repo', str(self.repo)], capture_output=True, text=True)
        self.assertEqual(planning.returncode, 0, planning.stdout)
        planning_snapshot = json.loads(planning.stdout)['projection_snapshot']['id']
        wrong_phase = [planning_snapshot if item == snapshot else item for item in cmd]
        p = subprocess.run(wrong_phase + ['--holds-for', planning_snapshot], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['code']), (1, 'stale_projection_snapshot'))
        plan_path = self.change / 'plan.md'
        original_plan = plan_path.read_text()
        plan_path.write_text(original_plan.replace(microcontract('2.2', writes='implementation.py'),
                                                   microcontract('2.2', writes='different.py')))
        code, changed_claim = self.run_guard('preflight')
        self.assertEqual(code, 0, changed_claim)
        claim_id = cast(dict[str, str], changed_claim['projection_snapshot'])['id']
        self.assertNotEqual(claim_id, changed_snapshot)
        p = subprocess.run(fresh + ['--holds-for', changed_snapshot], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['code']), (1, 'stale_projection_snapshot'))
        claim_cmd = [claim_id if item == snapshot else item for item in cmd]
        p = subprocess.run(claim_cmd + ['--holds-for', claim_id], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)['front']), (0, ['2.2']))
        plan_path.write_text(original_plan)
        tasks = self.change / 'tasks.md'
        tasks.write_text(tasks.read_text().replace('[ ] 2.1', '[~] 2.1'))
        code, locked = self.run_guard('preflight')
        self.assertEqual(code, 0, locked)
        lock_id = cast(dict[str, str], locked['projection_snapshot'])['id']
        lock_cmd = [lock_id if item == snapshot else item for item in cmd]
        p = subprocess.run(lock_cmd + ['--holds-for', lock_id], capture_output=True, text=True)
        lock_result = json.loads(p.stdout)
        self.assertEqual(p.returncode, 0, lock_result)
        self.assertEqual(lock_result['reserved'], ['2.1'])
        self.assertEqual(lock_result['front'], [])

    def test_b21_02_unmarked_legacy_route(self) -> None:
        self.artifacts()
        code, report = self.run_guard('preflight')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['projection_mode'], 'legacy_unqualified')
        self.assertNotIn('projection_snapshot', report)
        for fmt in ('ascii', 'mermaid'):
            p = subprocess.run(['/usr/bin/python3', str(GUARD.parent / 'task_dag.py'),
                                '--change', str(self.change), '--format', fmt], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('1.1', p.stdout)

    def test_b21_04_r2_help_without_typing_notrequired(self) -> None:
        script = '''import builtins, runpy, sys
original = builtins.__import__
def restricted(name, globals=None, locals=None, fromlist=(), level=0):
    if name == 'typing' and 'NotRequired' in fromlist:
        raise ImportError('simulated missing typing.NotRequired')
    return original(name, globals, locals, fromlist, level)
builtins.__import__ = restricted
sys.argv = [sys.argv[1], '--help']
runpy.run_path(sys.argv[0], run_name='__main__')
'''
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('usage:', proc.stdout)

    def test_b21_04_r2_typed_error_has_required_fields(self) -> None:
        script = ('import sys; sys.path.insert(0,sys.argv[1]); '
                  'from bridge_guard import GuardDiagnostic, CoverageIssue; '
                  'print(sorted(GuardDiagnostic.__required_keys__)); '
                  'print(sorted(CoverageIssue.__required_keys__))')
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD.parent)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.splitlines(), ["['code', 'message', 'status']", "['reason']"])

    def test_b21_04_r2_invalid_depends_on_safe_diagnostic(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', parents='PRIVATE-TOKEN'))
        code, report = self.run_guard('planning')
        self.assertEqual((code, report.get('code')), (1, 'invalid_input'))
        self.assertIn('plan.md:', report['message'])
        self.assertIn('task 1.1', report['message'])
        self.assertIn('invalid Depends on value', report['message'])
        self.assertNotIn('PRIVATE-TOKEN', report['message'])

    def test_b21_04_r2_dag_unknown_dependency_keeps_prefix(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', parents='9.9', needs='9.9 => output-9.9'))
        proc = subprocess.run(['/usr/bin/python3', str(GUARD.parent / 'task_dag.py'),
                               '--change', str(self.change)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn('plan.md:', proc.stderr)
        self.assertIn('unknown dependency 9.9', proc.stderr)

    def test_b21_04_r1_missing_spec_is_missing_input(self) -> None:
        self.artifacts()
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        code, report = self.run_guard('candidate')
        self.assertEqual((code, report.get('code')), (1, 'missing_input'))

    def test_b21_04_r1_invalid_and_stale_are_distinct(self) -> None:
        self.artifacts()
        digest = self.run_guard('candidate')[1]['candidate']
        evidence = self.verdict(digest)
        report_path = self.change / 'verify.md'
        valid = report_path.read_text()
        for value in ('', 'not-a-digest'):
            with self.subTest(field='verify', value=value):
                report_path.write_text(valid.replace(digest, value))
                code, report = self.run_guard('verify')
                self.assertEqual((code, report.get('code')), (1, 'invalid_input'))
        report_path.write_text(valid.replace(digest, '0' * 64))
        code, report = self.run_guard('verify')
        self.assertEqual((code, report.get('code')), (1, 'stale_candidate'))
        report_path.write_text(valid)
        evidence_path = self.change / 'evidence.json'
        for value, expected in ((None, 'invalid_input'), ('bad', 'invalid_input'), ('0' * 64, 'stale_candidate')):
            for field in ('candidate', 'review'):
                with self.subTest(field=field, value=value):
                    data = cast(dict[str, object], cast(object, json.loads(json.dumps(evidence))))
                    if field == 'candidate':
                        data['candidate'] = value
                    else:
                        review = cast(dict[str, object], data['review'])
                        review['candidate'] = value
                    evidence_path.write_text(json.dumps(data))
                    code, report = self.run_guard('verify')
                    self.assertEqual((code, report.get('code')), (1, expected))

    def test_b21_04_r1_blocked_ids_report_truncation_without_changing_grammar(self) -> None:
        self.artifacts()
        spec = self.change / 'specs/example/spec.md'
        spec.write_text('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                        'Decision: proposed\n#### Scenario: Case\nScenario ID: AC-OVER\n')
        for ids in (['1000000000000.1'], [f'1.{i}' for i in range(1, 18)]):
            with self.subTest(count=len(ids)):
                (self.change / 'tasks.md').write_text(''.join(f'- [ ] {item} Task\n' for item in ids))
                (self.change / 'plan.md').write_text(
                    MARKER + 'Bridge rule contract: 1\n' + ''.join(
                        microcontract(item) + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: blocked\n'
                        for item in ids))
                code, report = self.run_guard('preflight')
                self.assertEqual((code, report.get('rule_blocked_tasks')), (0, ids))
                code, report = self.run_guard('verify')
                self.assertEqual((code, report.get('code')), (1, 'rule_blocked'))
                self.assertEqual(report.get('rule_blocked_tasks'), ids[:16])
                self.assertEqual(report.get('rule_blocked_observed'), len(ids))
                self.assertEqual(report.get('rule_blocked_truncated'), len(ids) > 16)

    def test_b21_04_r1_known_graph_errors_preserve_safe_causes(self) -> None:
        self.artifacts()
        cases = (
            (microcontract('1.1', parents='9.9', needs='9.9 => output-9.9'), '- [ ] 1.1 A\n', ('unknown dependency', '1.1', '9.9')),
            (microcontract('1.1'), '- [ ] 1.2 B\n', ('ID mismatch', '1.1', '1.2')),
            (microcontract('1.1') + microcontract('1.1'), '- [ ] 1.1 A\n', ('duplicate task ID', '1.1')),
            (microcontract('1.1') + '- Depends on: none\n', '- [ ] 1.1 A\n', ('duplicate Depends on', '1.1')),
            (microcontract('1.1', parents='1.2, 1.2', needs='1.2 => output-1.2')
             + microcontract('1.2'), '- [ ] 1.1 A\n- [ ] 1.2 B\n', ('duplicate dependency', '1.1')),
            (microcontract('1.1', parents='1.2', needs='1.2 => output-1.2')
             + microcontract('1.2', parents='1.1', needs='1.1 => output-1.1'),
             '- [ ] 1.1 A\n- [ ] 1.2 B\n', ('dependency cycle', '1.1', '1.2')),
        )
        for plan, tasks, expected in cases:
            with self.subTest(expected=expected):
                (self.change / 'plan.md').write_text(MARKER + plan)
                (self.change / 'tasks.md').write_text(tasks)
                code, report = self.run_guard('planning')
                self.assertEqual((code, report.get('code')), (1, 'invalid_input'))
                for value in expected:
                    self.assertIn(value, report['message'])
                if expected[0] == 'ID mismatch':
                    self.assertIn('only in plan.md: 1.1', report['message'])
                    self.assertIn('only in tasks.md: 1.2', report['message'])

    def test_b21_04_r1_coverage_failure_adapter_is_bounded(self) -> None:
        script = (
            'import json,sys; sys.path.insert(0,sys.argv[1]); '
            'import bridge_guard as guard; '
            'adapter=getattr(guard,"coverage_diagnostic",None); '
            'serializer=getattr(guard,"serialize_diagnostic",None); '
            'diagnostic=getattr(guard,"GuardDiagnostic",None); '
            'omissions=[("expected_present", "src/a.py")]*20; '
            'uncertainties=[("inventory_unavailable", "outside/secret")]; '
            'print(json.dumps([json.loads(serializer(adapter(omissions, uncertainties, {"src/a.py"}))), '
            'json.loads(serializer(adapter(omissions[:1], [], {"src/a.py"})))] '
            'if callable(adapter) and callable(serializer) and diagnostic else None))'
        )
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD.parent)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = cast(object, json.loads(proc.stdout))
        self.assertIsInstance(result, list, 'typed coverage diagnostic adapter is missing')
        entries = cast(list[object], result)
        mixed = cast(dict[str, object], entries[0])
        incomplete = cast(dict[str, object], entries[1])
        coverage = cast(dict[str, object], mixed['coverage'])
        omissions = cast(dict[str, object], coverage['omissions'])
        uncertainties = cast(dict[str, object], coverage['uncertainties'])
        incomplete_coverage = cast(dict[str, object], incomplete['coverage'])
        incomplete_omissions = cast(dict[str, object], incomplete_coverage['omissions'])
        self.assertEqual((mixed['status'], mixed['code'], coverage['state']),
                         ('error', 'coverage_indeterminate', 'indeterminate'))
        self.assertEqual(omissions['observed'], 20)
        self.assertEqual(len(cast(list[object], omissions['details'])), 16)
        self.assertIs(omissions['truncated'], True)
        self.assertEqual(uncertainties['observed'], 1)
        self.assertNotIn('outside/secret', proc.stdout)
        self.assertNotIn('candidate', mixed)
        self.assertEqual((incomplete['code'], incomplete_coverage['state']),
                         ('coverage_incomplete', 'incomplete'))
        self.assertIs(incomplete_omissions['truncated'], False)

    def test_b21_04_preserves_safe_task_contract_causes(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        for tail, expected in (('```md\n', 'unclosed fence'),
                               ('  - Owner/resolver: Bob\n', 'unindented')):
            with self.subTest(expected=expected):
                base = microcontract('1.1')
                if expected == 'unindented':
                    base = base.replace('- Owner/resolver: Alice\n', '')
                plan.write_text(MARKER + base + tail)
                code, report = self.run_guard('planning')
                self.assertEqual(code, 1, report)
                self.assertIn(expected, report['message'])
        (self.change / 'tasks.md').write_text('- [x] 1.1 First\n- [ ] 1.2 Second\n')
        plan.write_text(MARKER + microcontract('1.1')
                        + microcontract('1.2', parents='1.1', needs='1.1 => wrong-output'))
        code, report = self.run_guard('planning')
        self.assertEqual(code, 1, report)
        for value in ('1.1', '1.2', 'Needs output'):
            self.assertIn(value, report['message'])

    def test_b21_04_preserves_safe_spec_and_verify_causes(self) -> None:
        self.artifacts()
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        spec.parent.rmdir()
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 1, report)
        self.assertIn('missing spec.md', report['message'])

    def test_b21_04_preserves_pending_plan_cause(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        plan.write_text(MARKER + microcontract('1.1') + '- [ ] pending fixture\n')
        self.verdict(self.run_guard('candidate')[1]['candidate'])
        code, report = self.run_guard('verify')
        self.assertEqual(code, 1, report)
        self.assertIn('pending plan checkbox', report['message'])

    def test_b21_04_preserves_spec_link_cause(self) -> None:
        self.artifacts()
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        spec.symlink_to(self.repo / 'implementation.py')
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 1, report)
        self.assertIn('linked specs', report['message'])

    def test_b21_04_preserves_verify_visibility_cause(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        digest = self.run_guard('candidate')[1]['candidate']
        self.verdict(digest)
        verify = self.change / 'verify.md'
        verify.write_text(verify.read_text().replace('\n' + digest + '\n', '\n    ' + digest + '\n'))
        code, report = self.run_guard('verify')
        self.assertEqual(code, 1, report)
        self.assertIn('visible Markdown', report['message'])

    def test_b21_04_preserves_rule_spec_comment_causes(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('1.1')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: ready\n')
        spec = self.change / 'specs/example/spec.md'
        for text, expected in (('<!--\n', 'unclosed block comment'),
                               ('<!--\n--> trailing\n', 'close block comments')):
            with self.subTest(expected=expected):
                spec.write_text(text)
                code, report = self.run_guard('planning')
                self.assertEqual(code, 1, report)
                self.assertIn(expected, report['message'])

    def test_b21_04_preserves_spec_search_limit_cause(self) -> None:
        self.artifacts()
        specs = self.change / 'specs'
        for index in range(8193):
            (specs / f'aux{index}').touch()
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 1, report)
        self.assertIn('directory search limit exceeded', report['message'])

    def test_b21_04_preserves_spec_input_limit_cause(self) -> None:
        self.artifacts()
        specs = self.change / 'specs'
        for index in range(512):
            folder = specs / f'case{index}'
            folder.mkdir()
            (folder / 'spec.md').write_text('spec\n')
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 1, report)
        self.assertIn('spec input limit exceeded', report['message'])

    def test_b21_04_unknown_contract_error_has_fixed_safe_fallback(self) -> None:
        script = ('import sys; sys.path.insert(0, sys.argv[1]); '
                  'import bridge_guard as guard; '
                  'guard.planning = lambda *args: (_ for _ in ()).throw('
                  'guard.InvalidContract("SECRET\\x1b[31m arbitrary details")); '
                  'sys.argv = ["guard", "planning", "--change", "."]; '
                  'raise SystemExit(guard.main())')
        proc = subprocess.run(['/usr/bin/python3', '-B', '-c', script, str(GUARD.parent)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(guard_result(proc.stdout), {
            'status': 'error', 'code': 'invalid_input', 'message': 'invalid contract',
        })
        self.assertEqual(proc.stderr, '')

    def test_b21_04_decoded_control_detection(self) -> None:
        nested: dict[str, object] = {'context': [{'field': 'before\u001bafter'}]}
        self.assertNotIn('\u001b', json.dumps(nested))
        with self.assertRaises(AssertionError):
            for text in decoded_strings(nested):
                self.assertNotIn('\u001b', text)

    def test_b21_04_contract_diagnostic_never_echoes_source_prose(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [ ] 2.1 First\n')
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('2.1')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: blocked\n')
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        spec.parent.rmdir()
        spec = self.change / 'specs/PRIVATE-PATH/spec.md'
        spec.parent.mkdir()
        spec.write_text('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                        'Decision: proposed\n#### Scenario: PRIVATE-TITLE\n')
        for phase in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(phase=phase):
                code, report = self.run_guard(phase)
                self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
                self.assertIn('Scenario ID', report['message'])
                self.assertIn('scenario', report['message'])
                self.assertRegex(report['message'], r'\b(?:line|:)\s*5\b')
                for text in decoded_strings(report):
                    self.assertNotIn('PRIVATE', text)
                    self.assertNotIn('\u001b', text)

    def test_b21_04_other_contract_errors_do_not_expose_spec_path(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [ ] 2.1 First\n')
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('2.1')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: blocked\n')
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        spec.parent.rmdir()
        spec = self.change / 'specs/PRIVATE-PATH/spec.md'
        spec.parent.mkdir()
        spec.write_text('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                        'Decision: secret value\n#### Scenario: Case\nScenario ID: AC-OVER\n')
        for phase in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(phase=phase):
                code, report = self.run_guard(phase)
                self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
                self.assertIn('Decision', report['message'])
                for text in decoded_strings(report):
                    self.assertNotIn('PRIVATE', text)
                    self.assertNotIn('secret value', text)

    def test_b21_04_reference_failure_does_not_echo_path(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('1.1')
            + 'Rule scenario: BR-LIMIT => AC-LOCAL\nRule readiness: ready\n')
        (self.change / 'specs/example/spec.md').write_text(
            '## ADDED Requirements\n### Requirement: Consumer\n'
            'Rule reference: BR-LIMIT => PRIVATE-PATH/secret.md#limit\n'
            '#### Scenario: Local case\nScenario ID: AC-LOCAL\n')
        for phase in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(phase=phase):
                code, report = self.run_guard(phase)
                self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
                self.assertIn('Rule reference', report['message'])
                for text in decoded_strings(report):
                    self.assertNotIn('PRIVATE', text)
                    self.assertNotIn('secret', text)

    def test_b21_04_duplicate_rule_does_not_echo_spec_path(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('1.1')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: ready\n')
        spec = self.change / 'specs/example/spec.md'
        spec.unlink()
        spec.parent.rmdir()
        spec = self.change / 'specs/PRIVATE-PATH/spec.md'
        spec.parent.mkdir()
        spec.write_text('## ADDED Requirements\n### Requirement: First\nRule: BR-LIMIT\n'
                        'Decision: approved\n#### Scenario: First\nScenario ID: AC-OVER\n'
                        '### Requirement: Second\nRule: BR-LIMIT\nDecision: approved\n')
        for phase in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(phase=phase):
                code, report = self.run_guard(phase)
                self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
                self.assertIn('duplicate Rule', report['message'])
                self.assertNotIn('PRIVATE', ' '.join(decoded_strings(report)))

    def test_b21_04_diagnostic_wire(self) -> None:
        self.artifacts()
        manifest = self.change / 'candidate-manifest.json'
        original = manifest.read_text()
        manifest.unlink()
        code, report = self.run_guard()
        self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'missing_input'))
        self.assertTrue(report['message'])
        manifest.write_text('{broken')
        code, report = self.run_guard()
        self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
        manifest.write_text(json.dumps({'paths': [{'path': '../secret\u001b[31m', 'state': 'present'}]}))
        code, report = self.run_guard()
        self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'invalid_input'))
        self.assertNotIn('secret', json.dumps(report))
        for text in decoded_strings(report):
            self.assertNotIn('\u001b', text)
        manifest.write_text(original)
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 0, report)
        self.assertEqual(report['status'], 'ok')
        self.verdict(report['candidate'])
        (self.repo / 'implementation.py').write_text('changed\n')
        code, report = self.run_guard('verify')
        self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'stale_candidate'))
        self.assertTrue(report['message'])
        proc = subprocess.run(['/usr/bin/python3', str(GUARD), 'preflight'], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)

    def test_b21_04_rule_blocked_verify(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [ ] 2.1 First\n')
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\n' + microcontract('2.1')
            + 'Rule scenario: BR-LIMIT => AC-OVER\nRule readiness: blocked\n')
        spec = self.change / 'specs/example/spec.md'
        spec.write_text('## ADDED Requirements\n### Requirement: Limit\nRule: BR-LIMIT\n'
                        'Decision: proposed\n#### Scenario: Reject over limit\nScenario ID: AC-OVER\n')
        code, report = self.run_guard('preflight')
        self.assertEqual((code, report['status'], report.get('rule_blocked_tasks')), (0, 'ok', ['2.1']))
        code, report = self.run_guard('verify')
        self.assertEqual((code, report['status'], report.get('code')), (1, 'error', 'rule_blocked'))
        self.assertEqual(report.get('rule_blocked_tasks'), ['2.1'])
        self.assertTrue(report['message'])
        spec.write_text(spec.read_text().replace('BR-LIMIT', 'BR-OTHER'))
        code, report = self.run_guard('verify')
        self.assertEqual(code, 1)
        self.assertNotEqual(report.get('code'), 'rule_blocked')

    def test_missing_planning_artifacts_stop_preflight(self) -> None:
        self.assertTrue(GUARD.is_file(), 'read-only bridge guard is missing')
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_pure_characterization_accepts_linked_passes_without_red(self) -> None:
        self.artifacts()
        (self.repo / 'implementation.py').unlink()
        test_path: str = 'tests/test_characterization.py'
        test_file: Path = self.repo / test_path
        test_file.parent.mkdir()
        (self.change / 'candidate-manifest.json').write_text(json.dumps({
            'paths': [{'path': test_path, 'state': 'present'}],
        }))
        (self.change / 'plan.md').write_text(
            MARKER + microcontract('1.1', writes=test_path)
            + '- Test evidence: characterization\n')
        self.assertEqual(self.run_guard('planning')[0], 0)
        self.assertEqual(self.run_guard('preflight')[0], 0)
        test_file.write_text('assert len("abc") == 3\n')
        base: str = self.git('rev-parse', 'HEAD')
        digest: str = self.run_guard('candidate')[1]['candidate']
        cmd: str = 'python tests/test_characterization.py'
        proof: dict[str, str] = {
            'command': cmd, 'outcome': 'passed', 'details': 'observed count equals three',
        }
        self.verdict(digest)
        evidence: dict[str, object] = {
            'candidate': digest,
            'tasks': [{'id': '1.1', 'plan': '1.1', 'characterization': {
                'base': base, 'baseline': proof, 'candidate': proof,
            }}],
            'structural': {'command': 'validate', 'result': 'pass'},
            'review': {'reviewer': 'independent reviewer', 'status': 'pass',
                       'candidate': digest, 'characterization_tasks': ['1.1']},
            'unresolved': [],
        }
        path: Path = self.change / 'evidence.json'
        path.write_text(json.dumps(evidence))
        result, report = self.run_guard('verify')
        self.assertEqual(result, 0, report)
        for details, accepted in (
            ('no tests ran', False),
            ('2 tests collected', False),
            ('collected 2 items', False),
            ('2 deselected, 1 warning', False),
            ('collected 2 items\n1 passed, 1 deselected, 0 errors\nexit code 0', True),
            ('=== 1 passed, 0 errors ===\n2 tests collected', True),
            *((details, green_ok) for details, green_ok, _ in COLLECTION_CASES),
        ):
            for lane in ('baseline', 'candidate'):
                with self.subTest(details=details, lane=lane):
                    characterization = {'base': base, 'baseline': proof, 'candidate': proof,
                                        lane: {**proof, 'details': details}}
                    path.write_text(json.dumps({**evidence, 'tasks': [
                        {'id': '1.1', 'plan': '1.1', 'characterization': characterization},
                    ]}))
                    result, report = self.run_guard('verify')
                    self.assertEqual(result, 0 if accepted else 1, report)
        invalid_records: tuple[dict[str, object], ...] = (
            {'base': 'different base', 'baseline': proof, 'candidate': proof},
            {'base': base, 'candidate': proof},
            {'base': base, 'baseline': proof, 'candidate': {**proof, 'command': 'test other'}},
            {'base': base, 'baseline': proof, 'candidate': {**proof, 'details': 'test skipped'}},
        )
        for record in invalid_records:
            with self.subTest(record=record):
                path.write_text(json.dumps({**evidence, 'tasks': [
                    {'id': '1.1', 'plan': '1.1', 'characterization': record},
                ]}))
                self.assertEqual(self.run_guard('verify')[0], 1)
        missing_review = {**evidence, 'review': {'reviewer': 'independent reviewer',
                                                'status': 'pass', 'candidate': digest}}
        path.write_text(json.dumps(missing_review))
        self.assertEqual(self.run_guard('verify')[0], 1)
        path.write_text(json.dumps(evidence))
        test_file.write_text('assert len("abcd") == 4\n')
        self.assertEqual(self.run_guard('verify')[0], 1)

    def test_verify_accepts_pass_when_fixture_asserts_a_real_sqlite_error(self) -> None:
        self.artifacts()
        (self.repo / 'implementation.py').unlink()
        test_path = 'test_missing_table.py'
        test_file = self.repo / test_path
        test_file.write_text(
            'import sqlite3\nimport unittest\n'
            'with sqlite3.connect(":memory:") as db:\n'
            '    with unittest.TestCase().assertRaisesRegex(sqlite3.OperationalError, "^no such table: absent$") as caught:\n'
            '        db.execute("SELECT * FROM absent")\n'
            'print(f"passed; asserted existing SQLite error: {caught.exception}")\n')
        command = ['/usr/bin/python3', test_path]
        baseline = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertEqual(baseline.stdout.strip(), 'passed; asserted existing SQLite error: no such table: absent')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({
            'paths': [{'path': test_path, 'state': 'present'}],
        }))
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1', writes=test_path)
                                             + '- Test evidence: characterization\n')
        digest = self.run_guard('candidate')[1]['candidate']
        report = self.verdict(digest)
        candidate = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertEqual(candidate.stdout, baseline.stdout)
        path = self.change / 'evidence.json'
        details = candidate.stdout.strip()
        proof = {'command': ' '.join(command), 'outcome': 'passed', 'details': details}
        case = {'base': self.git('rev-parse', 'HEAD'), 'baseline': proof, 'candidate': proof}
        evidence: dict[str, object] = {
            **report, 'review': {**report['review'], 'characterization_tasks': ['1.1']},
            'tasks': [{'id': '1.1', 'plan': '1.1', 'characterization': case}],
        }
        path.write_text(json.dumps(evidence))
        result, readback = self.run_guard('verify')
        self.assertEqual(result, 0, readback)

        for invalid in ('tests failed', 'tests skipped', 'execution incomplete', 'not run',
                        'passed; asserted SQLite error: no such table; tests skipped',
                        'passed; asserted tests skipped', 'passed; asserted execution incomplete',
                        'passed; asserted 1 skipped', 'passed; asserted exit status 1',
                        'passed; asserted', 'passed; asserted SQLite error\nnot run'):
            with self.subTest(details=invalid):
                bad_case = {**case, 'candidate': {**proof, 'details': invalid}}
                path.write_text(json.dumps({**evidence, 'tasks': [
                    {'id': '1.1', 'plan': '1.1', 'characterization': bad_case},
                ]}))
                self.assertEqual(self.run_guard('verify')[0], 1)

    def test_planning_rejects_characterization_path_collisions_before_manifest(self) -> None:
        self.artifacts()
        (self.change / 'candidate-manifest.json').unlink()
        (self.change / 'tasks.md').write_text('- [ ] 1.1 Characterization\n- [ ] 1.2 Other work\n')
        path = self.change / 'plan.md'
        for char_path, other_path in (('tests/test_a.py', 'tests/test_a.py'),
                                      ('tests/test_a.py', 'tests'),
                                      ('tests', 'tests/test_a.py')):
            for other_is_characterization in (False, True):
                with self.subTest(char_path=char_path, other_path=other_path,
                                  other_is_characterization=other_is_characterization):
                    other = microcontract('1.2', writes=other_path).replace('Owner/resolver: Alice', 'Owner/resolver: Bob')
                    if other_is_characterization:
                        other += '- Test evidence: characterization\n'
                    path.write_text(MARKER + microcontract('1.1', writes=char_path)
                                    + '- Test evidence: characterization\n' + other)
                    code, report = self.run_guard('planning')
                    self.assertEqual(code, 1, report)
                    for value in ('1.1', '1.2', 'exclusive present'):
                        self.assertIn(value, report['message'])
                    for text in decoded_strings(report):
                        self.assertNotIn('Alice', text)
                        self.assertNotIn('Bob', text)

        for owner in ('Private owner token', 'Private\u001b[31mowner'):
            with self.subTest(owner=owner):
                first = microcontract('1.1', writes='tests/test_a.py').replace('Owner/resolver: Alice', 'Owner/resolver: ' + owner)
                second = microcontract('1.2', writes='tests/test_a.py').replace('Owner/resolver: Alice', 'Owner/resolver: Bob')
                path.write_text(MARKER + first + '- Test evidence: characterization\n' + second)
                code, report = self.run_guard('planning')
                self.assertEqual(code, 1, report)
                for value in ('1.1', '1.2', 'exclusive present'):
                    self.assertIn(value, report['message'])
                for text in decoded_strings(report):
                    self.assertNotIn('Private', text)
                    self.assertNotIn('Bob', text)
                    self.assertNotIn('\u001b', text)

        path.write_text(MARKER + microcontract('1.1', writes='tests/test_a.py')
                        + '- Test evidence: characterization\n'
                        + microcontract('1.2', writes='tests/test_ab.py'))
        self.assertEqual(self.run_guard('planning')[0], 0)
        path.write_text(MARKER + microcontract('1.1', writes='tests')
                        + microcontract('1.2', writes='tests/test_a.py'))
        self.assertEqual(self.run_guard('planning')[0], 0)

    def test_mixed_candidate_requires_red_green_for_behavior_task(self) -> None:
        self.artifacts()
        test_path = 'tests/test_characterization.py'
        test_file = self.repo / test_path
        test_file.parent.mkdir()
        test_file.write_text('assert len("abc") == 3\n')
        manifest = self.change / 'candidate-manifest.json'
        manifest.write_text(json.dumps({'paths': [
            {'path': test_path, 'state': 'present'},
            {'path': 'implementation.py', 'state': 'present'},
        ]}))
        plan = self.change / 'plan.md'
        characterization = MARKER + microcontract('1.1', writes=test_path) + '- Test evidence: characterization\n'
        plan.write_text(characterization + microcontract('1.2', writes='implementation.py'))
        (self.change / 'tasks.md').write_text('- [x] 1.1 Characterization\n- [x] 1.2 Change behavior\n')
        base = self.git('rev-parse', 'HEAD')
        digest = self.run_guard('candidate')[1]['candidate']
        original = self.verdict(digest)
        behavior: TaskEvidence = {**original['tasks'][0], 'id': '1.2', 'plan': '1.2'}
        proof = {'command': 'test existing', 'outcome': 'passed', 'details': 'observed count equals three'}
        historical = {'id': '1.1', 'plan': '1.1', 'characterization': {
            'base': base, 'baseline': proof, 'candidate': proof,
        }}
        evidence: dict[str, object] = {
            **original, 'tasks': [historical, behavior],
            'review': {**original['review'], 'characterization_tasks': ['1.1']},
        }
        path = self.change / 'evidence.json'
        path.write_text(json.dumps(evidence))
        self.assertEqual(self.run_guard('verify')[0], 0)
        path.write_text(json.dumps({**evidence, 'tasks': [historical, {
            **historical, 'id': '1.2', 'plan': '1.2',
        }]}))
        self.assertEqual(self.run_guard('verify')[0], 1)

        for writes, diagnostic in (('none', 'manifest path'),
                                   (f'implementation.py, {test_path}', 'exclusive present')):
            with self.subTest(writes=writes):
                plan.write_text(characterization + microcontract('1.2', writes=writes))
                code, report = self.run_guard('preflight')
                self.assertEqual(code, 1, report)
                self.assertIn(diagnostic, report['message'])

    def test_preflight_custom_base_without_remote_and_bad_base(self) -> None:
        self.artifacts()
        self.assertEqual(self.run_guard()[0], 0)
        self.assertNotEqual(self.run_guard(base='missing')[0], 0)
        self.git('checkout', '--orphan', 'other')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '--allow-empty', '-qm', 'unrelated')
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_reject_outside_and_symlink_escape(self) -> None:
        self.artifacts()
        outside = Path(self.tmp.name) / 'outside'
        outside.mkdir()
        (outside / 'secret').write_text('dummy')
        link = self.repo / 'escape'
        link.symlink_to(outside, target_is_directory=True)
        self.assertNotEqual(self.run_guard(change=outside)[0], 0)
        self.assertNotEqual(self.run_guard(change=link)[0], 0)
        (self.change / 'design.md').unlink()
        (self.change / 'design.md').symlink_to(outside / 'secret')
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_verdict_requires_positive_unambiguous_and_fresh_candidate(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        for decision in ('', '- [ ] PASS', '- [x] PASS\n- [X] FAIL', '```\n- [x] PASS\n```'):
            self.verdict(digest, decision)
            self.assertNotEqual(self.run_guard('verify')[0], 0, decision)
        self.verdict(digest)
        self.assertEqual(self.run_guard('verify')[0], 0)
        (self.change / 'design.md').write_text('changed\n')
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_unfinished_tasks_and_mandatory_checks_stop(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest, checks='- [x] structural\n- [ ] tests\n- [x] review')
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_ignored_planning_artifact_is_bound(self) -> None:
        self.artifacts()
        (self.repo / '.gitignore').write_text('openspec/\n')
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        (self.change / 'design.md').write_text('changed ignored artifact\n')
        self.assertNotEqual(self.run_guard('verify')[0], 0)
        (self.change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_source_contract_has_no_unsafe_shortcuts(self) -> None:
        schema = (GUARD.parents[1] / 'schema.yaml').read_text()
        self.assertIn('bridge_guard.py', schema)
        self.assertNotIn('origin/main', schema)
        self.assertNotIn("! grep -q", schema)
        self.assertNotIn('openspec archive -y', schema)
        self.assertIn('version: 2', schema)

    def test_missing_typed_evidence_cannot_pass(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        (self.change / 'evidence.json').unlink()
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_indented_fence_cannot_hide_unfinished_task(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [X] 1.1 First\n    ```\n- [ ] 1.2 Hidden\n    ```\n')
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_nested_spec_is_supported(self) -> None:
        self.artifacts()
        spec = self.change / 'specs/example/spec.md'
        nested = self.change / 'specs/example/nested/spec.md'
        nested.parent.mkdir()
        spec.rename(nested)
        self.assertEqual(self.run_guard()[0], 0)

    def test_missing_manifest_stops_preflight(self) -> None:
        self.artifacts()
        (self.change / 'candidate-manifest.json').unlink()
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_manifest_freshness_and_reports(self) -> None:
        self.artifacts()
        (self.repo / '.gitignore').write_text('implementation.py\n')
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        self.assertEqual(self.run_guard('verify')[0], 0)
        (self.change / 'retrospective.md').write_text('report\n')
        self.assertEqual(self.run_guard('verify')[0], 0)
        (self.repo / 'implementation.py').write_text('changed\n')
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_manifest_deletion_and_mutation_fail(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        (self.repo / 'implementation.py').unlink()
        self.assertNotEqual(self.run_guard('verify')[0], 0)
        (self.repo / 'implementation.py').write_text('implementation\n')
        (self.repo / 'added.py').write_text('added\n')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [{'path': 'implementation.py', 'state': 'present'}, {'path': 'added.py', 'state': 'present'}]}))
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_fences_and_inrepo_symlinks(self) -> None:
        self.artifacts()
        (self.change / 'tasks.md').write_text('- [X] 1.1 First\n```text\n- [ ] 2.1 example\n```\n')
        self.assertEqual(self.run_guard()[0], 0)
        (self.change / 'tasks.md').write_text('- [X] 1.1 First\n```\n- [ ] 2.1 example\n~~~\n')
        self.assertNotEqual(self.run_guard()[0], 0)
        (self.change / 'tasks.md').write_text('- [X] 1.1 First\n')
        (self.change / 'design.md').unlink()
        (self.change / 'design.md').symlink_to(self.repo / 'implementation.py')
        self.assertNotEqual(self.run_guard()[0], 0)

    def test_missing_plan_mapping_and_contradiction_fail(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text('content\n')
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        self.assertNotEqual(self.run_guard('verify')[0], 0)
        (self.change / 'plan.md').write_text('## Task 1.1\n')
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        with (self.change / 'verify.md').open('a') as stream:
            stream.write('\n## Evidence\nMandatory integration test NOT VERIFIED; review FAIL.\n')
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_workflow_uses_explicit_source_metadata(self) -> None:
        workflow = (GUARD.parents[2] / '.github/workflows/version-check.yml').read_text()
        self.assertIn('source-versions.json', workflow)
        self.assertNotIn("grep -E '^\\| v1", workflow)

    def test_ci_runs_offline_checks_before_pinned_schema(self) -> None:
        workflow = (GUARD.parents[2] / '.github/workflows/validate-schemas.yml').read_text()
        self.assertIn('unittest discover', workflow)
        self.assertIn('source-versions.json', workflow)
        self.assertIn('jq -er', workflow)
        self.assertLess(workflow.index('unittest discover'), workflow.index('Install OpenSpec CLI'))
        self.assertNotIn('npm install -g @fission-ai/openspec\n', workflow)

    def test_actual_weekly_jq_filters(self) -> None:
        metadata = GUARD.parents[1] / 'source-versions.json'
        workflow = (GUARD.parents[2] / '.github/workflows/version-check.yml').read_text()
        filters = [line.split("jq -er '", 1)[1].split("' ", 1)[0]
                   for line in workflow.splitlines() if "=$(jq -er '" in line]
        self.assertEqual(len(filters), 2)
        for expr in filters:
            self.assertEqual(subprocess.run(['/usr/bin/jq', '-er', expr, str(metadata)], capture_output=True).returncode, 0)
            for invalid in ('{}', '{"openspec":"1.2.3;echo bad","superpowers":"v1.2.3;bad"}'):
                self.assertNotEqual(subprocess.run(['/usr/bin/jq', '-er', expr], input=invalid, text=True, capture_output=True).returncode, 0)

    def test_red_green_outcomes_are_typed(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        evidence = self.verdict(digest)
        path = self.change / 'evidence.json'
        for red, green in [('pass', 'pass'), ('expected failure', 'error: tests skipped'),
                           ('expected failure', 'expected failure observed')]:
            evidence['tasks'][0]['red']['outcome'] = red
            evidence['tasks'][0]['green']['outcome'] = green
            path.write_text(json.dumps(evidence))
            self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_shipped_plan_template_heading(self) -> None:
        self.artifacts()
        template = (GUARD.parents[1] / 'templates/plan.md').read_text()
        plan = self.change / 'plan.md'
        plan.write_text(template.replace('<!-- stable tasks.md ID -->', 'Implement feature'))
        self.assertNotEqual(self.run_guard('candidate')[0], 0, 'incomplete new template passed')
        plan.write_text(MARKER + microcontract('1.1', writes='implementation.py'))
        digest = self.run_guard()[1]['candidate']
        self.verdict(digest)
        self.assertEqual(self.run_guard('verify')[0], 0)

    def test_planning_needs_only_plan_and_tasks_and_does_not_write(self) -> None:
        change = Path(self.tmp.name) / 'planning only'
        change.mkdir()
        (change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        (change / 'tasks.md').write_text('- [ ] 1.1 First\n')
        before = {p.name: p.read_bytes() for p in change.iterdir()}
        command = ['/usr/bin/python3', str(GUARD), 'planning', '--change', str(change)]
        proc = subprocess.run(command,
                              capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(guard_result(proc.stdout)['status'], 'ok')
        self.assertEqual(before, {p.name: p.read_bytes() for p in change.iterdir()})
        (change / 'plan.md').write_text(microcontract('1.1'))
        proc = subprocess.run(command, capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn('contract marker', guard_result(proc.stdout)['message'])

    def test_all_guard_phases_reject_incomplete_marked_contract(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        plan.write_text(MARKER + microcontract('1.1').replace('- Owner/resolver: Alice\n', ''))
        self.verdict('obsolete')
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(command=command):
                result, report = self.run_guard(command)
                self.assertEqual(result, 1)
                self.assertIn('task 1.1', report['message'])
                self.assertIn('Owner/resolver', report['message'])

    def test_all_guard_phases_reject_microcontract_field_inside_raw_html(self) -> None:
        self.artifacts()
        plan = microcontract('1.1').replace('- Owner/resolver: Alice\n',
                                          '<pre>\n- Owner/resolver: Alice\n</pre>\n')
        (self.change / 'plan.md').write_text(MARKER + plan)
        _, report = self.run_guard('candidate')
        self.verdict(report.candidate_or('no candidate'))
        for command in ('planning', 'preflight', 'candidate', 'verify'):
            with self.subTest(command=command):
                result, report = self.run_guard(command)
                self.assertEqual(result, 1)
                self.assertIn('plan.md:', report['message'])
                self.assertIn('raw HTML', report['message'])

    def test_verify_rejects_unfinished_checkbox_with_noncanonical_bullet(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        (self.change / 'tasks.md').write_text('- [x] 1.1 First\n* [ ] 1.2 Unfinished\n')
        _, report = self.run_guard('candidate')
        self.verdict(report.candidate_or('no candidate'))
        result, report = self.run_guard('verify')
        self.assertEqual(result, 1)
        self.assertIn('tasks.md:2: expected a top-level checkbox', report['message'])

    def test_marked_verify_requires_report_sections_in_visible_markdown(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        digest = self.run_guard('candidate')[1]['candidate']
        self.verdict(digest)
        path = self.change / 'verify.md'
        report = path.read_text()
        for hidden in ('<pre>\n' + report + '## Footer\n</pre>\n',
                       '<!--\n' + report + '## Footer\n-->\n',
                       report.replace('\n' + digest + '\n', '\n    ' + digest + '\n')):
            with self.subTest(start=hidden.splitlines()[0]):
                path.write_text(hidden)
                self.assertEqual(self.run_guard('verify')[0], 1)
        path.write_text(report + '\n## Examples\n<!-- ## Candidate - [ ] FAIL -->\n'
                        '```html\n<pre>\n## Overall Decision\n- [ ] FAIL\n</pre>\n```\n')
        self.assertEqual(self.run_guard('verify')[0], 0)

    def test_marked_verify_checks_pending_plan_steps_in_visible_markdown(self) -> None:
        self.artifacts()
        path = self.change / 'plan.md'
        plan = MARKER + microcontract('1.1')
        for pending in ('* [ ]', '+ [~]', '1. [ ]', '  > 1) + [ ]'):
            with self.subTest(pending=pending):
                path.write_text(plan + pending + ' Run mandatory acceptance fixture\n')
                self.verdict(self.run_guard('candidate')[1]['candidate'])
                self.assertEqual(self.run_guard('verify')[0], 1)
        path.write_text(plan + '* [x] Ran fixture\n> 1. [X] Checked output\n'
                        '+ [Fixture info](docs.md)\n<!-- 1. [ ] Example -->\n'
                        '```md\n* [ ] Example\n```\n')
        self.verdict(self.run_guard('candidate')[1]['candidate'])
        self.assertEqual(self.run_guard('verify')[0], 0)

    def test_marked_planning_rejects_duplicate_resource_field_with_extra_spacing(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1')
                                            + '-  Shared resources: db:fixture\n')
        result, report = self.run_guard('planning')
        self.assertEqual(result, 1)
        self.assertIn('Shared resources', report['message'])

    def test_marked_verify_does_not_hide_pending_step_after_quoted_comment_opener(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1')
                                            + 'The opener is `<!--`.\n'
                                            + '- [ ] Run mandatory acceptance fixture\n'
                                            + 'The closer is `-->`.\n')
        _, report = self.run_guard('candidate')
        self.verdict(report.candidate_or('no candidate'))
        result, report = self.run_guard('verify')
        self.assertEqual(result, 1)
        self.assertIn('comment delimiter', report['message'])

    def test_legacy_candidate_does_not_activate_contract_from_ordinary_prose(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        with plan.open('a') as stream:
            stream.write('Bridge task contract details are tracked by the owner.\n')
        result, report = self.run_guard('candidate')
        self.assertEqual(result, 0, report)
        self.verdict(report['candidate'])
        self.assertEqual(self.run_guard('verify')[0], 0)

    def test_candidate_marker_discovery_ignores_legacy_inline_comment_example(self) -> None:
        self.artifacts()
        path = self.change / 'plan.md'
        example = 'Example: <!--\nBridge task contract: 1\n-->\n'
        path.write_text(example + path.read_text())
        result, report = self.run_guard('candidate')
        self.assertEqual(result, 0, report)
        path.write_text(example + MARKER + microcontract('1.1'))
        result, report = self.run_guard('candidate')
        self.assertEqual(result, 1)
        self.assertIn('comment must close on the same line', report['message'])
        path.write_text(MARKER + microcontract('1.1') + MARKER)
        result, report = self.run_guard('candidate')
        self.assertEqual(result, 1)
        self.assertIn('duplicate bridge task contract marker', report['message'])

    def test_marked_planning_accepts_indented_single_line_code_span(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1') + '  ```literal```\n')
        result, report = self.run_guard('planning')
        self.assertEqual(result, 0, report)

    def test_marked_planning_rejects_escaped_comment_delimiter_before_extra_task(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        (self.change / 'tasks.md').write_text('- [ ] 1.1 Existing task\n\nLiteral \\<!-- in prose.\n\n'
                                              '- [ ] 1.2 Real extra task\n\nLiteral --> in prose.\n')
        result, report = self.run_guard('planning')
        self.assertEqual(result, 1)
        self.assertIn('tasks.md:3: escaped comment delimiter', report['message'])

    def test_marked_planning_rejects_ambiguous_comment_openers_before_extra_task(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        for opener in ('Literal \\` then `<!--` in prose.', '    <!-- code example'):
            with self.subTest(opener=opener):
                (self.change / 'tasks.md').write_text('- [ ] 1.1 Existing task\n\n' + opener
                                                      + '\n\n- [ ] 1.2 Visible\n\nLiteral --> in prose.\n')
                result, report = self.run_guard('planning')
                self.assertEqual(result, 1)
                self.assertIn('tasks.md:3:', report['message'])

    def test_marked_planning_rejects_multiline_inline_syntax_and_indented_fences(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        for tail, diagnostic in (
            ('  <!-- comment inside first item\n- [ ] 1.2 Extra top-level item\n\n-->\n',
             'comment must close on the same line'),
            ('The example starts `on this line\n<!-- literal -->\nand ends here`.\n',
             'inline code must close on the same line'),
            ('  ```\n- [ ] 1.2 Extra\n\n```\n', 'indented fence'),
        ):
            with self.subTest(diagnostic=diagnostic):
                (self.change / 'tasks.md').write_text('- [ ] 1.1 Existing\n' + tail)
                result, report = self.run_guard('planning')
                self.assertEqual(result, 1)
                self.assertIn('tasks.md:2:', report['message'])
                self.assertIn(diagnostic, report['message'])

    def test_legacy_guard_does_not_load_the_helper_for_ordinary_bridge_prose(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        plan.write_text('## Task 1.1\nImplement the bridge from the old route.\n')
        script = Path(self.tmp.name) / GUARD.name
        script.write_bytes(GUARD.read_bytes())
        result, report = self.run_guard('candidate', script=script)
        self.assertEqual(result, 0, report)
        self.verdict(report['candidate'])
        self.assertEqual(self.run_guard('verify', script=script)[0], 0)

    def test_add_modify_delete_lifecycle(self) -> None:
        self.artifacts()
        (self.repo / 'old.py').write_text('old')
        manifest = {'paths': [{'path': 'implementation.py', 'state': 'present'},
                              {'path': 'new.py', 'state': 'present'},
                              {'path': 'old.py', 'state': 'absent'}]}
        (self.change / 'candidate-manifest.json').write_text(json.dumps(manifest))
        self.assertEqual(self.run_guard('preflight')[0], 0)
        (self.repo / 'implementation.py').write_text('modified')
        (self.repo / 'new.py').write_text('added')
        (self.repo / 'old.py').unlink()
        digest = self.run_guard('candidate')[1]['candidate']
        self.verdict(digest)
        self.assertEqual(self.run_guard('verify')[0], 0)
        (self.change / 'retrospective.md').write_text('report')
        self.assertEqual(self.run_guard('verify')[0], 0)
        (self.repo / 'old.py').write_text('reappeared')
        self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_green_details_must_not_contradict_outcome(self) -> None:
        self.artifacts()
        digest = self.run_guard()[1]['candidate']
        record = self.verdict(digest)
        path = self.change / 'evidence.json'
        for detail in ('error: tests skipped', 'expected failure observed'):
            record['tasks'][0]['green']['details'] = detail
            path.write_text(json.dumps(record))
            self.assertNotEqual(self.run_guard('verify')[0], 0)

    def test_legacy_observations_distinguish_execution_reports_from_domain(self) -> None:
        self.artifacts()
        plan = self.change / 'plan.md'
        for plan_text in ('## Task 1.1\nExisting plan.\n', MARKER + microcontract('1.1')):
            plan.write_text(plan_text)
            digest = self.run_guard('candidate')[1]['candidate']
            evidence = self.verdict(digest)
            path = self.change / 'evidence.json'
            for phase, details, expected in (
                ('green', 'passed; asserted the runner exited with code 1', 1),
                ('green', 'passed; asserted test run did not complete', 1),
                ('green', 'passed; asserted unittest reported OK (skipped=1)', 1),
                ('green', 'Ran 0 tests in 0.000s, OK', 1),
                ('green', 'Ran 12 tests: 12 passed, 0 errors', 0),
                ('green', 'test passed; zero errors', 0),
                ('green', 'Ran 12 tests: 11 passed, 1 error', 1),
                ('green', 'Ran 12 tests: 11 passed, 0 errors', 1),
                ('green', 'Error: test process crashed', 1),
                ('green', 'test run failed with exit code 1', 1),
                ('green', '============================== 1 skipped in 0.01s ==============================', 1),
                ('green', '========================= 1 failed, 2 passed in 0.01s ==========================', 1),
                ('green', '=== 1 skipped, 2 deselected in 0.01s ===', 1),
                ('green', 'Ran 1 test: 1 passed, exit code 1', 1),
                ('green', 'Ran 1 test: 1 passed, exit code 1, runner fixture', 1),
                ('green', 'Ran 1 test: 1 passed, exit code 0', 0),
                ('green', '=================== 2 passed, 1 warning in 0.01s ===================', 0),
                ('red', 'tests skipped', 1),
                ('red', 'run interrupted before assertion', 1),
                ('red', 'runner exited with code 1', 1),
                ('red', 'tests passed; expected assertion', 1),
                ('red', 'expected assertion; Ran 1 test: 1 passed, 0 errors', 1),
                ('red', 'AssertionError: expected 3, got 2\nRan 1 test in 0.000s\nFAILED (failures=2)', 1),
                ('red', 'AssertionError: expected 3, got 2\nRan 1 test in 0.000s\nFAILED (failures=2, unexpected successes=1)', 1),
                ('red', 'AssertionError: expected 3, got 2\nRan 1 test in 0.000s\nFAILED (failures=1)', 0),
                ('red', 'expected assertion\n=== 1 failed, 2 passed in 0.01s ===', 0),
                ('red', 'AssertionError: expected 3, got 2', 0),
            ):
                with self.subTest(marked=plan_text.startswith(MARKER), phase=phase, details=details):
                    task = evidence['tasks'][0]
                    task['red']['details'] = details if phase == 'red' else 'expected assertion'
                    task['green']['details'] = details if phase == 'green' else 'all checks passed'
                    path.write_text(json.dumps(evidence))
                    status, result = self.run_guard('verify')
                    self.assertEqual(status, expected, result)

    def test_verify_requires_effective_results_in_recognized_pytest_summaries(self) -> None:
        self.artifacts()
        cases: tuple[tuple[str, bool, bool], ...] = (
            # Details, valid GREEN, valid RED (when an assertion is also reported).
            ('=== no tests ran in 0.01s ===', False, False),
            ('collected 0 items\n=== no tests ran in 0.01s ===', False, False),
            ('no tests ran in 0.01s', False, False),
            ('=== no tests collected in 0.01s ===', False, False),
            ('2 tests collected in 0.01s', False, False),
            ('2 tests collected', False, False),
            ('collected 2 items', False, False),
            ('collected 2 items\nexit code 0', False, False),
            ('Ran 2 tests\ncollected 2 items', False, False),
            ('=== collected 2 items / 2 deselected / 0 selected ===\n1 passed', False, False),
            ('no tests ran', False, False),
            ('=== no tests ran ===', False, False),
            ('2 deselected, 1 warning', False, False),
            ('=== 2 deselected, 1 warning ===', False, False),
            ('=== 1 warning in 0.01s ===', False, False),
            ('=== passed in 0.01s ===', False, False),
            ('2 deselected in 0.01s', False, False),
            ('=== 0 passed, 0 failed, 0 errors in 0.01s ===', False, False),
            ('=== no tests ran in 0.01s ===\n=== 1 passed, 1 failed in 0.02s ===', False, False),
            ('collected 0 items\n=== 1 passed in 0.01s ===', False, False),
            ('1 passed\ncollected 0 items', False, False),
            ('collected 2 items\n1 passed, 0 errors, 1 deselected', True, False),
            ('1 passed, 0 errors\n2 tests collected in 0.01s', True, False),
            ('collected 2 items\n1 failed, 1 passed, 0 errors', False, True),
            ('collected 2 items\nRan 2 tests\nOK', True, False),
            ('collected 3 items / 1 deselected / 2 selected\n=== 1 failed, 1 passed, 0 errors ===', False, True),
            ('=== no tests ran in 61.00s (0:01:01) ===', False, False),
            ('collected 3 items\n=== 1 passed, 2 deselected, 1 warning in 0.01s ===', True, False),
            ('=== 1 passed in 61.00s (0:01:01) ===', True, False),
            ('2 passed, 0 errors in 0.01s', True, False),
            ('1 passed, 0 errors', True, False),
            ('1 passed, 1 fail, 0 errors', False, True),
            ('Ran 2 tests: 1 passed, 0 errors', False, False),
            ('=== 1 passed, 0 errors ===', True, False),
            ('Ran 1 test\n=== 2 passed, 0 errors ===', False, False),
            ('1 passed, 0 errors\nRan 2 tests', False, False),
            ('exit code 1\n1 passed, 1 failed, 0 errors', False, True),
            ('1 passed, 1 failed, 0 errors\nexit code 0', False, False),
            ('2 passed, 1 failed, 0 errors in 0.01s', False, True),
            ('=== 2 passed, 1 failed in 0.01s ===', False, True),
            ('asserted SQLite error: no such table in 0.01s', True, True),
            ('=== SQLite fixture opened in 0.01s ===', True, True),
            ('collected 2 items from the SQLite fixture', True, True),
            *COLLECTION_CASES,
        )
        for plan_text in ('## Task 1.1\nExisting plan.\n', MARKER + microcontract('1.1')):
            (self.change / 'plan.md').write_text(plan_text)
            code, candidate = self.run_guard('candidate')
            self.assertEqual(code, 0, candidate)
            evidence = self.verdict(candidate['candidate'])
            task = evidence['tasks'][0]
            for details, green_ok, red_ok in cases:
                for phase, accepted in (('green', green_ok), ('red', red_ok)):
                    with self.subTest(marked=plan_text.startswith(MARKER), phase=phase, details=details):
                        task['red']['details'] = f'expected assertion\n{details}' if phase == 'red' else 'expected assertion'
                        task['green']['details'] = details if phase == 'green' else 'all checks passed'
                        (self.change / 'evidence.json').write_text(json.dumps(evidence))
                        status, report = self.run_guard('verify')
                        self.assertEqual(status, 0 if accepted else 1, report)

    def test_verify_reconciles_actual_unittest_summary_and_process_exit(self) -> None:
        self.artifacts()
        fixture = self.repo / 'test_fixture.py'
        command = ['/usr/bin/python3', '-m', 'unittest', 'test_fixture']
        source = 'import unittest\nclass Fixture(unittest.TestCase):\n    def test_count(self) -> None:\n        self.assertEqual(len({!r}), 3)\n'
        fixture.write_text(source.format('ab'))
        red = subprocess.run(command, cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(red.returncode, 1, red.stderr)
        self.assertIn('AssertionError: 2 != 3', red.stderr)
        self.assertIn('FAILED (failures=1)', red.stderr)
        fixture.write_text(source.format('abc'))
        green = subprocess.run(command, cwd=self.repo, capture_output=True, text=True, check=True)
        self.assertIn('Ran 1 test', green.stderr)
        self.assertIn('OK', green.stderr)
        for plan_text in ('## Task 1.1\nExisting plan.\n', MARKER + microcontract('1.1')):
            with self.subTest(marked=plan_text.startswith(MARKER)):
                (self.change / 'plan.md').write_text(plan_text)
                evidence = self.verdict(self.run_guard('candidate')[1]['candidate'])
                task = evidence['tasks'][0]
                task['red']['details'] = f'{red.stderr}\nexit code {red.returncode}'
                task['green']['details'] = f'{green.stderr}\nexit code {green.returncode}'
                (self.change / 'evidence.json').write_text(json.dumps(evidence))
                status, report = self.run_guard('verify')
                self.assertEqual(status, 0, report)

    def test_structured_observations_validate_counts_completion_and_assertion(self) -> None:
        self.artifacts()
        (self.change / 'plan.md').write_text(MARKER + microcontract('1.1'))
        digest = self.run_guard('candidate')[1]['candidate']
        evidence = self.verdict(digest)
        evidence_path = self.change / 'evidence.json'
        green: dict[str, object] = {'state': 'completed', 'tests': 12, 'passed': 12,
                                    'failed': 0, 'errors': 0, 'skipped': 0, 'exit_code': 0}
        red: dict[str, object] = {**green, 'passed': 11, 'failed': 1, 'exit_code': 1,
                                  'assertion': {'expected': 'count is 12', 'actual': 'count is 11'}}
        red_record: dict[str, object] = {'command': 'test fixture', 'outcome': 'expected_failure', 'execution': red}
        green_record: dict[str, object] = {'command': 'test fixture', 'outcome': 'passed', 'execution': green,
                                          'observation': 'asserted domain error: missing source table'}
        cases: tuple[tuple[str, dict[str, object], int], ...] = (
            ('green', {}, 0),
            ('green', {'tests': 0, 'passed': 0}, 1),
            ('green', {'tests': 11}, 1),
            ('green', {'skipped': 1, 'passed': 11}, 1),
            ('green', {'errors': 1, 'passed': 11}, 1),
            ('green', {'state': 'interrupted'}, 1),
            ('green', {'exit_code': 1}, 1),
            ('green', {'tests': True}, 1),
            ('red', {'assertion': {}}, 1),
            ('red', {'assertion': {'expected': '12', 'actual': '12'}}, 1),
            ('red', {'state': 'interrupted'}, 1),
        )
        for phase, override, expected in cases:
            with self.subTest(phase=phase, override=override):
                task: dict[str, object] = {'id': '1.1', 'plan': '1.1', 'red': red_record, 'green': green_record}
                original = red_record if phase == 'red' else green_record
                execution = red if phase == 'red' else green
                task[phase] = {**original, 'execution': {**execution, **override}}
                evidence_path.write_text(json.dumps({**evidence, 'tasks': [task]}))
                status, report = self.run_guard('verify')
                self.assertEqual(status, expected, report)

    def test_absent_path_with_symlink_parent_rejected(self) -> None:
        self.artifacts()
        (self.repo / 'link').symlink_to(self.repo / 'missing', target_is_directory=True)
        (self.change / 'candidate-manifest.json').write_text(json.dumps({'paths': [{'path': 'link/new.py', 'state': 'absent'}]}))
        self.assertNotEqual(self.run_guard('preflight')[0], 0)

    def test_review_a6_task_index_links_do_not_break_guard(self) -> None:
        self.artifacts()
        for plan in ('## Task 1.1\nLegacy plan.\n', MARKER + microcontract('1.1')):
            (self.change / 'plan.md').write_text(plan)
            tasks = self.change / 'tasks.md'
            tasks.write_text('- [Design](design.md)\n- [x] 1.1 Actual\n')
            code, candidate = self.run_guard('candidate')
            self.assertEqual(code, 0, candidate)
            self.verdict(candidate['candidate'])
            self.assertEqual(self.run_guard('verify')[0], 0)
            tasks.write_text(tasks.read_text() + '- [?] 1.1 Invalid\n')
            self.assertEqual(self.run_guard('candidate')[0], 1)

    def test_adjust_a6_standalone_guard_accepts_markdown_link_variants(self) -> None:
        self.artifacts()
        script = self.repo / 'guard.py'
        script.write_bytes(GUARD.read_bytes())
        tasks = self.change / 'tasks.md'
        for link in ('- [Design](design.md "Design notes")', '- [Design][notes]'):
            with self.subTest(link=link):
                index = link + '\n- [x] 1.1 Actual\n\n[notes]: design.md\n'
                tasks.write_text(index)
                code, candidate = self.run_guard('candidate', script=script)
                self.assertEqual(code, 0, candidate)
                self.verdict(candidate['candidate'])
                self.assertEqual(self.run_guard('verify', script=script)[0], 0)
                for bad in ('- [?] 1.1 [Design][notes]', '- [x] 1.1 Duplicate', '- [x][notes]'):
                    tasks.write_text(index + bad + '\n')
                    self.assertEqual(self.run_guard('candidate', script=script)[0], 1)


    def test_adjust_a6_guard_links_allow_attached_prose_in_both_modes(self) -> None:
        self.artifacts()
        standalone = self.repo / 'guard.py'
        standalone.write_bytes(GUARD.read_bytes())
        for mode, plan, script in (('legacy', '## Task 1.1\nLegacy plan.\n', standalone),
                                   ('marked', MARKER + microcontract('1.1'), GUARD)):
            (self.change / 'plan.md').write_text(plan)
            for link in ('[Design](design.md)', '[Design](design.md "Design notes")', '[Design][notes]'):
                for suffix in ('.', ', for context', ' and see the notes'):
                    with self.subTest(mode=mode, link=link, suffix=suffix):
                        (self.change / 'tasks.md').write_text(
                            f'- {link}{suffix}\n- [x] 1.1 Actual\n\n[notes]: design.md\n')
                        code, report = self.run_guard('candidate', script=script)
                        self.assertEqual(code, 0, report)


if __name__ == '__main__':
    unittest.main()
