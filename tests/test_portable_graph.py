"""BR-GRAPH acceptance through the real task reader and planning guard."""

from hashlib import sha256
import json
import subprocess
import sys
from typing import cast

from bridge.compat import project_legacy
from test_bridge_guard import GUARD, GuardFixture, GuardResult, guard_result
from test_task_dag import MARKER, SCRIPT, microcontract


TASK_MARKER = 'Bridge task contract: 2\n'
SKILL_MARKER = 'Bridge skill contract: 1\n'
RULE_MARKER = 'Bridge rule contract: 1\n'
SKILLS = '- Skills executor: none\n- Skills reviewer: none\n- Skills qa: none\n'
PROFILES = '- Profiles: implementation, review, qa\n'
CHECK = '- Check: test_counter.py\n'
INDEPENDENCE = '- Semantic review: independent\n'
FIXTURE_TRACE = '- Trace: REQ-FIXTURE => DEC-FIXTURE\n'
COUNTER_TRACE = '- Trace: REQ-COUNTER => DEC-LIMIT\n'
OVER = 'Rule scenario: BR-LIMIT => AC-OVER\n'
AT = 'Rule scenario: BR-LIMIT => AC-AT\n'
READINESS = 'Rule readiness: ready\n'

FIXTURE_REQUIREMENT = (
    '### Requirement: Keep the fixture stable\n'
    'Requirement ID: REQ-FIXTURE\nDecision ID: DEC-FIXTURE\n'
    'The fixture SHALL use the pinned inputs.\n'
    '#### Scenario: Reopen fixture\n- **WHEN** inputs are unchanged\n'
    '- **THEN** the same inputs are restored\n'
)
COUNTER_REQUIREMENT = (
    '### Requirement: Respect the counter limit\n'
    'Requirement ID: REQ-COUNTER\nDecision ID: DEC-LIMIT\n'
    'The fixture SHALL enforce the counter limit.\n'
    'Rule: BR-LIMIT\nDecision: approved\n'
    '#### Scenario: Reject over limit\nScenario ID: AC-OVER\n'
    '- **WHEN** the fixture receives count 4\n- **THEN** the fixture rejects count 4\n'
    '#### Scenario: Accept at limit\nScenario ID: AC-AT\n'
    '- **WHEN** the fixture receives count 3\n- **THEN** the fixture accepts count 3\n'
)
SPEC = '## ADDED Requirements\n\n' + COUNTER_REQUIREMENT + '\n' + FIXTURE_REQUIREMENT
REMOVED = ('## REMOVED Requirements\n\n### Requirement: Retire the old counter\n'
           '**Reason**: The old counter is no longer reachable.\n'
           '**Migration**: Switch to the replacement counter.\n'
           '**Delta ID**: DELTA-REMOVE\n**Decision ID**: DEC-RETIRE\n')
RENAMED = ('## RENAMED Requirements\n\n- FROM: `### Requirement: Counter output`\n'
           '- TO: `### Requirement: Counter result`\n'
           '**Delta ID**: DELTA-RENAME\n**Decision ID**: DEC-RENAME\n')
REMOVED_TRACE = '- Trace: DELTA-REMOVE => DEC-RETIRE\n'
RENAMED_TRACE = '- Trace: DELTA-RENAME => DEC-RENAME\n'


def portable(task: str, *, parent: str = 'none', resources: str = 'none',
             writes: str = 'none', contrast: str = '') -> str:
    """Extend the shared v1 fixture with the new required task declarations."""
    needs = f'{parent} => output-{parent}' if parent != 'none' else 'none'
    part = microcontract(task, parents=parent, needs=needs, writes=writes, resources=resources)
    if contrast == OVER:
        part = part.replace('The fixture returns count 3', 'The fixture rejects count 4')
    elif contrast == AT:
        part = part.replace('The fixture returns count 3', 'The fixture accepts count 3')
    return (part + SKILLS + PROFILES + CHECK + INDEPENDENCE
            + (COUNTER_TRACE + contrast + READINESS if contrast else FIXTURE_TRACE))


PLAN = (TASK_MARKER + SKILL_MARKER + RULE_MARKER
        + '\nSkills are none because the fixture exercises contract behavior only.\n\n'
        + portable('1.1', writes='implementation.py')
        + portable('1.2', parent='1.1', resources='port:8080', contrast=OVER)
        + portable('1.3', parent='1.1', resources='port:8080', contrast=AT)
        + portable('1.4', parent='1.2')
        + portable('1.5', parent='1.4')
        + portable('1.6'))
BOXES = (TASK_MARKER + '- [x] 1.1 Produce the fixture\n- [ ] 1.2 Test the rejection\n'
         '- [ ] 1.3 Test the boundary\n- [ ] 1.4 Consume the above-limit result\n'
         '- [ ] 1.5 Consume the derived result\n- [ ] 1.6 Independent work\n')


def coverage(task_ids: list[str]) -> str:
    """Bind the fixture's write path with the existing coverage contract."""
    return '\n## Candidate coverage\n\n```json\n' + json.dumps({
        'version': 1,
        'slices': [{'id': 'counter', 'task_ids': task_ids,
                    'inventory': [{'path': 'implementation.py', 'kind': 'file'}],
                    'required_inputs': [],
                    'outputs': [{'path': 'implementation.py', 'state': 'present'}],
                    'exclusions': []}],
    }) + '\n```\n'


def counter_observer(spec: str, plan: str) -> tuple[str, ...]:
    """Compare the count-4 outcome in this fixture, not rule metadata."""
    contrast = spec.split('Scenario ID: AC-OVER\n', 1)[1].split('\n#### Scenario:', 1)[0]
    task = plan.split('## Task 1.2:', 1)[1].split('\n## Task ', 1)[0]
    expected = next(line.removeprefix('- **THEN** ') for line in contrast.splitlines()
                    if line.startswith('- **THEN** '))
    proposed = next(line.removeprefix('- Acceptance: ') for line in task.splitlines()
                    if line.startswith('- Acceptance: '))
    return () if expected.casefold() == proposed.casefold() else ('1.2',)


class PortableGraphTest(GuardFixture):
    """Separate structural checks, resource projections and semantic observations."""

    def setUp(self) -> None:
        super().setUp()
        self.artifacts()
        self.plan = self.change / 'plan.md'
        self.tasks = self.change / 'tasks.md'
        self.spec = self.change / 'specs/example/spec.md'
        self.coverage = coverage(['1.1', '1.2', '1.3', '1.4', '1.5', '1.6'])
        self.plan.write_text(PLAN + self.coverage)
        self.tasks.write_text(BOXES)
        self.spec.write_text(SPEC)

    def planning_cli(self, *args: str) -> tuple[int, GuardResult]:
        command = ['/usr/bin/python3', '-B', str(GUARD)]
        proc = subprocess.run(command + list(args) + [
            '--change', str(self.change), '--require-coverage', '--require-skills',
        ], capture_output=True, text=True, timeout=5)
        self.assertTrue(proc.stdout, proc.stderr)
        return proc.returncode, guard_result(proc.stdout)

    def snapshot(self) -> str:
        code, result = self.planning_cli('planning')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['projection_mode'], 'marked')
        self.assertIn('structure only', str(result['notice']))
        identifier = cast(dict[str, object], result['projection_snapshot']).get('id')
        self.assertIsInstance(identifier, str)
        return cast(str, identifier)

    def projection(self, snapshot: str, *held: str) -> tuple[int, GuardResult]:
        holds = [arg for task in held for arg in ('--hold', task)]
        return self.planning_cli('project', '--phase', 'planning', '--snapshot', snapshot,
                                 '--holds-for', snapshot, '--format', 'json', *holds)

    def rejected(self, *diagnostics: str) -> None:
        code, result = self.planning_cli('planning')
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'invalid_input')
        for diagnostic in diagnostics:
            self.assertIn(diagnostic, result['message'])

    def test_marked_producer_unblocks_both_consumers_but_resource_serializes(self) -> None:
        snapshot = self.snapshot()
        code, result = self.projection(snapshot)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['dependency_ready'], ['1.2', '1.3', '1.6'])
        self.assertEqual(result['front'], ['1.2', '1.6'])
        self.assertIn('resource port:8080: 1.2, 1.3', str(result['conflicts']))

        self.tasks.write_text(BOXES.replace('[x] 1.1', '[ ] 1.1'))
        code, stale = self.projection(snapshot)
        self.assertEqual((code, stale['code']), (1, 'stale_projection_snapshot'))
        refreshed = self.snapshot()
        code, waiting = self.projection(refreshed)
        self.assertEqual(code, 0, waiting)
        self.assertEqual(waiting['dependency_ready'], ['1.1', '1.6'])
        self.assertEqual(waiting['front'], ['1.1', '1.6'])

        sys.path.insert(0, str(SCRIPT.parent))
        try:
            from task_dag import read_contract
            parsed, _, _ = read_contract(self.plan.read_text(), self.tasks.read_text(), require_skills=True)
        finally:
            sys.path.pop(0)
        self.assertEqual(parsed['1.1'].output, 'output-1.1')
        self.assertEqual(parsed['1.2'].needs, {'1.1': 'output-1.1'})
        self.assertEqual(parsed['1.3'].needs, {'1.1': 'output-1.1'})

    def test_structural_pass_does_not_override_independent_semantic_hold(self) -> None:
        aligned_holds = counter_observer(self.spec.read_text(), self.plan.read_text())
        self.assertEqual(aligned_holds, ())
        inverted = PLAN.replace('- Acceptance: The fixture rejects count 4',
                                '- Acceptance: The fixture accepts count 4')
        self.assertEqual(counter_observer(self.spec.read_text(), inverted), ('1.2',))
        aligned = self.snapshot()
        self.plan.write_text(inverted + self.coverage)
        reviewed = self.snapshot()
        self.assertNotEqual(aligned, reviewed)
        observed_holds = counter_observer(self.spec.read_text(), self.plan.read_text())
        code, result = self.projection(reviewed, *observed_holds)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['dependency_ready'], ['1.2', '1.3', '1.6'])
        self.assertEqual(result['held'], ['1.2', '1.4', '1.5'])
        self.assertEqual(result['front'], ['1.3', '1.6'])
        self.assertNotIn('authorized', result)

    def test_new_plan_requires_visible_version_markers(self) -> None:
        for marker, diagnostic in ((TASK_MARKER, 'task contract'), (SKILL_MARKER, 'skill contract'),
                                   (RULE_MARKER, 'rule contract')):
            with self.subTest(marker=marker.strip()):
                self.plan.write_text(PLAN.replace(marker, '', 1) + self.coverage)
                self.rejected(diagnostic)
        self.plan.write_text(PLAN + self.coverage)
        self.tasks.write_text(BOXES.replace(TASK_MARKER, f'<!-- {TASK_MARKER.strip()} -->\n'))
        self.rejected('tasks.md', 'task contract')

    def test_older_plan_marker_cannot_downgrade_a_new_index(self) -> None:
        self.plan.write_text(PLAN.replace(TASK_MARKER, MARKER, 1) + self.coverage)
        self.rejected('tasks.md', 'task contract')

    def test_task_markers_must_precede_task_and_checkbox(self) -> None:
        self.plan.write_text(PLAN.replace(TASK_MARKER, '', 1) + TASK_MARKER + self.coverage)
        self.rejected('plan.md', 'task contract', 'before')
        self.plan.write_text(PLAN + self.coverage)
        self.tasks.write_text(BOXES.removeprefix(TASK_MARKER) + TASK_MARKER)
        self.rejected('tasks.md', 'task contract', 'before')

    def test_fenced_plan_marker_is_diagnosed_as_missing(self) -> None:
        self.plan.write_text(PLAN.replace(TASK_MARKER, f'```md\n{TASK_MARKER}```\n', 1) + self.coverage)
        self.rejected('plan.md', 'task contract', 'marker')

    def test_preflight_without_flags_rejects_unmarked_plan_with_v2_index(self) -> None:
        self.plan.write_text('## Task 1.1: Historical work\nPlan implementation.\n')
        self.tasks.write_text(TASK_MARKER + '- [ ] 1.1 Unmatched index\n')
        code, result = self.run_guard('preflight')
        self.assertEqual(code, 1, result)
        self.assertEqual(result['code'], 'invalid_input')
        self.assertIn('plan.md', result['message'])
        self.assertIn('task contract', result['message'])
        self.assertNotIn('projection_mode', result)

    def test_dag_cli_cannot_downgrade_a_new_index_without_plan_marker(self) -> None:
        stripped = PLAN
        for part in (TASK_MARKER, SKILL_MARKER, RULE_MARKER, SKILLS, OVER, AT, READINESS):
            stripped = stripped.replace(part, '')
        self.plan.write_text(stripped)
        proc = subprocess.run(['/usr/bin/python3', '-B', str(SCRIPT), '--change', str(self.change)],
                              capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, 2, (proc.stdout, proc.stderr))
        self.assertIn('tasks.md', proc.stderr)
        self.assertIn('task contract', proc.stderr)
        self.assertNotIn('Next front:', proc.stdout)

    def test_new_task_fields_have_concrete_values_and_exact_arity(self) -> None:
        for old, replacement, field in (
            ('- Owner/resolver: Alice\n', '', 'Owner/resolver'),
            (COUNTER_TRACE, '', 'Trace'),
            (PROFILES, '- Profiles: implementation, qa\n', 'Profiles'),
            (CHECK, '- Check: test_*.py\n', 'Check'),
            (INDEPENDENCE, '- Semantic review: executor\n', 'Semantic review'),
        ):
            with self.subTest(field=field):
                before, target = PLAN.split('## Task 1.2:', 1)
                self.plan.write_text(before + '## Task 1.2:' + target.replace(old, replacement, 1) + self.coverage)
                self.rejected('1.2', field)

    def test_proof_targets_accept_two_exact_unique_paths(self) -> None:
        sys.path.insert(0, str(SCRIPT.parent))
        try:
            from task_dag import read_contract
            targets = 'test_counter.py, tests/test_limits.py'
            try:
                parsed, _, _ = read_contract(PLAN.replace(CHECK, f'- Check: {targets}\n', 1), BOXES)
            except ValueError as error:
                self.fail(f'two literal proof targets should be accepted: {error}')
            self.assertEqual(parsed['1.1'].fields['Check'], [targets])
        finally:
            sys.path.pop(0)

    def test_proof_targets_reject_placeholder_duplicate_or_wildcard(self) -> None:
        for target in ('pending', 'n/a', 'none', 'test_*.py',
                       'test_counter.py, test_counter.py', 'test_counter.py, pending'):
            with self.subTest(target=target):
                self.plan.write_text(PLAN.replace(CHECK, f'- Check: {target}\n', 1) + self.coverage)
                self.rejected('1.1', 'Check')

    def test_mismatched_upstream_output_rejects_both_task_ids(self) -> None:
        self.plan.write_text(PLAN.replace('1.1 => output-1.1', '1.1 => wrong-output', 1) + self.coverage)
        self.rejected('1.2', '1.1', 'Needs')

    def test_cycle_rejects_the_task_ids(self) -> None:
        self.plan.write_text(PLAN.replace('- Depends on: none\n- Needs: none\n',
                              '- Depends on: 1.2\n- Needs: 1.2 => output-1.2\n', 1) + self.coverage)
        self.rejected('dependency cycle', '1.1', '1.2')

    def test_rule_pair_must_belong_to_the_tasks_requirement_and_decision(self) -> None:
        for wanted in ('- Trace: REQ-MISSING => DEC-LIMIT\n',
                       '- Trace: REQ-COUNTER => DEC-FIXTURE\n', FIXTURE_TRACE):
            with self.subTest(trace=wanted.strip()):
                self.plan.write_text(PLAN.replace(COUNTER_TRACE, wanted, 1) + self.coverage)
                self.rejected('1.2')

    def test_orphaned_rule_contrast_is_reported_by_id(self) -> None:
        self.spec.write_text(SPEC.replace('\n### Requirement: Keep the fixture stable',
                             '\n#### Scenario: Another limit case\nScenario ID: AC-ORPHAN\n'
                             '- **WHEN** count is missing\n- **THEN** reject the input\n'
                             '\n### Requirement: Keep the fixture stable'))
        self.rejected('BR-LIMIT', 'AC-ORPHAN')

    def test_reference_does_not_inherit_replaced_canonical_contrast(self) -> None:
        anchored = COUNTER_REQUIREMENT.replace('Respect the counter limit', 'Respect the counter limit {#limit}')
        baseline = self.repo / 'openspec/specs/example/spec.md'
        baseline.parent.mkdir(parents=True)
        baseline.write_text(anchored.replace('Requirement ID: REQ-COUNTER\nDecision ID: DEC-LIMIT\n', ''))
        consuming = ('### Requirement: Use the counter\nRequirement ID: REQ-CONSUMER\nDecision ID: DEC-LIMIT\n'
                     'The caller SHALL use the approved limit.\n'
                     'Rule reference: BR-LIMIT => openspec/specs/example/spec.md#limit\n'
                     '#### Scenario: Accept a valid consumer input\nScenario ID: AC-CONSUME\n')
        self.spec.write_text('## MODIFIED Requirements\n' + anchored
                             + '\n## ADDED Requirements\n' + FIXTURE_REQUIREMENT + '\n' + consuming)
        task = portable('1.4', parent='1.2')
        consumer = task.replace(FIXTURE_TRACE, '- Trace: REQ-CONSUMER => DEC-LIMIT\n')
        consumer += 'Rule scenario: BR-LIMIT => AC-CONSUME\n'
        self.plan.write_text(PLAN.replace(task, consumer + READINESS) + self.coverage)
        code, result = self.planning_cli('planning', '--repo', str(self.repo))
        self.assertEqual(code, 0, result)

        self.plan.write_text(PLAN.replace(task, consumer + OVER + READINESS) + self.coverage)
        code, result = self.planning_cli('planning', '--repo', str(self.repo))
        self.assertEqual(code, 1, result)
        self.assertIn('AC-OVER', result['message'])
        self.assertIn('1.4', result['message'])

    def test_nonmaterial_requirements_use_trace_without_inventing_rules(self) -> None:
        self.spec.write_text('## ADDED Requirements\n' + FIXTURE_REQUIREMENT)
        self.tasks.write_text(TASK_MARKER + '- [ ] 1.1 Deliver the fixture\n')
        self.plan.write_text(TASK_MARKER + SKILL_MARKER
                             + portable('1.1', writes='implementation.py') + coverage(['1.1']))
        snapshot = self.snapshot()
        code, result = self.projection(snapshot)
        self.assertEqual(code, 0, result)
        self.assertEqual(result['front'], ['1.1'])

        self.spec.write_text(self.spec.read_text() + '\n'
                             + FIXTURE_REQUIREMENT.replace('REQ-FIXTURE', 'REQ-LOST')
                             .replace('DEC-FIXTURE', 'DEC-ORPHAN'))
        self.rejected('REQ-LOST', 'Trace')

    def test_material_specs_cannot_bypass_opt_in_by_dropping_links(self) -> None:
        plan = PLAN
        for field in (RULE_MARKER, OVER, AT, READINESS):
            plan = plan.replace(field, '')
        self.plan.write_text(plan + self.coverage)
        self.rejected('rule contract', 'BR-LIMIT')

    def test_native_rename_and_removal_only_need_no_active_requirements(self) -> None:
        self.tasks.write_text(TASK_MARKER + '- [ ] 1.1 Update the historical counter\n')
        for spec, trace in ((REMOVED, REMOVED_TRACE), (RENAMED, RENAMED_TRACE)):
            with self.subTest(trace=trace):
                self.spec.write_text(spec)
                self.plan.write_text(TASK_MARKER + SKILL_MARKER
                                     + portable('1.1', writes='implementation.py').replace(FIXTURE_TRACE, trace)
                                     + coverage(['1.1']))
                code, result = self.projection(self.snapshot())
                self.assertEqual(code, 0, result)
                self.assertEqual(result['front'], ['1.1'])
                self.assertFalse(result.get('rule_blocked_tasks'))

    def test_mixed_deltas_bind_each_native_operation_to_its_task(self) -> None:
        self.spec.write_text(SPEC + '\n' + RENAMED + '\n' + REMOVED
                             + 'Rule: BR-RETIRED\nDecision: blocked\n')
        plan = PLAN.replace(FIXTURE_TRACE, FIXTURE_TRACE + REMOVED_TRACE + RENAMED_TRACE, 1)
        self.plan.write_text(plan + self.coverage)
        self.snapshot()
        self.plan.write_text(plan.replace(RENAMED_TRACE, '') + self.coverage)
        self.rejected('Trace', 'DELTA-RENAME')
        self.plan.write_text(plan.replace('DELTA-RENAME => DEC-RENAME', 'DELTA-RENAME => DEC-RETIRE')
                             + self.coverage)
        self.rejected('1.1', 'DELTA-RENAME', 'DEC-RETIRE')
        self.plan.write_text(plan + self.coverage)
        self.spec.write_text(self.spec.read_text().replace('- TO: `### Requirement: Counter result`\n', ''))
        self.rejected('DELTA-RENAME', 'FROM/TO')

    def test_each_rename_pair_requires_its_own_delta_metadata(self) -> None:
        self.spec.write_text(SPEC + '\n' + RENAMED
                             + '- FROM: `### Requirement: Second old name`\n'
                             + '- TO: `### Requirement: Second new name`\n')
        self.plan.write_text(PLAN.replace(FIXTURE_TRACE, FIXTURE_TRACE + RENAMED_TRACE, 1) + self.coverage)
        self.rejected('rename', 'Delta ID')

    def test_22_task_skill_and_rule_v1_remain_readable(self) -> None:
        self.plan.write_text(MARKER + SKILL_MARKER + RULE_MARKER
                             + microcontract('1.1', writes='implementation.py') + SKILLS
                             + OVER + AT + READINESS + coverage(['1.1']))
        self.tasks.write_text('- [ ] 1.1 Historical marked task\n')
        self.spec.write_text('## ADDED Requirements\n' + COUNTER_REQUIREMENT
                             .replace('Requirement ID: REQ-COUNTER\nDecision ID: DEC-LIMIT\n', ''))
        before = self.plan.read_bytes()
        code, result = self.projection(self.snapshot())
        self.assertEqual(code, 0, result)
        self.assertEqual(result['front'], ['1.1'])
        self.assertEqual(self.plan.read_bytes(), before)

    def test_legacy_index_does_not_reinterpret_unrelated_prose_as_a_marker(self) -> None:
        self.plan.write_text(MARKER + SKILL_MARKER + microcontract('1.1', writes='implementation.py')
                             + SKILLS + coverage(['1.1']))
        self.tasks.write_text('Bridge task contract: see the historical plan for details.\n\n'
                              '- [ ] 1.1 Historical marked task\n')
        code, result = self.planning_cli('planning')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['projection_mode'], 'marked')

    def test_compat_reader_loads_same_dag_without_an_ambient_sibling(self) -> None:
        bundle_root = SCRIPT.parents[2]
        report = project_legacy(
            bundle_root,
            manifest_sha256=sha256((bundle_root / 'bridge/components.json').read_bytes()).hexdigest(),
            dag_sha256=sha256(SCRIPT.read_bytes()).hexdigest(),
            plan_text=MARKER + SKILL_MARKER + microcontract('1.1') + SKILLS,
            tasks_text='- [ ] 1.1 Historical marked task\n',
        )
        self.assertEqual(report['front'], ['1.1'])
        self.assertIs(report['authorized'], False)

    def test_unmarked_legacy_preflight_remains_explicitly_unqualified(self) -> None:
        self.plan.write_text('## Task 1.1: Historical work\nPlan implementation.\n')
        self.tasks.write_text('- [x] 1.1 Historical unmarked task\n')
        self.spec.write_text('Legacy specification\n')
        before = (self.plan.read_bytes(), self.tasks.read_bytes())
        code, result = self.run_guard('preflight')
        self.assertEqual(code, 0, result)
        self.assertEqual(result['projection_mode'], 'legacy_unqualified')
        self.assertNotIn('projection_snapshot', result)
        self.assertEqual((self.plan.read_bytes(), self.tasks.read_bytes()), before)
        self.rejected('task contract')
