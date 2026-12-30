"""Offline behavioral contrasts for BR-PROOF."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
from unittest.mock import patch

if str(Path(__file__).resolve().parents[1] / 'superpowers-bridge/scripts') not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'superpowers-bridge/scripts'))

import bridge_guard as guard
from bridge import evidence as proof
from test_bridge_guard import GuardFixture
from test_task_dag import MARKER, microcontract


RETROSPECTIVE = b'The first verification already passed.\n'
EXTERNAL_RULES = (('BR-PROOF', 'AC-PROOF-INVALID'), ('BR-PROOF', 'AC-PROOF-VALID'))


def command(*argv: str, output: str, red: bool = False) -> proof.Command:
    return proof.Command(argv, proof.Result(1 if red else 0, output, 2, int(red)))


def change_event(observed: proof.Observed, event: proof.Event, **updates: object) -> proof.Observed:
    return replace(observed, events=tuple(
        replace(item, **updates) if item.id == event.id else item for item in observed.events))


class PortableReceiptTest(GuardFixture):
    def setUp(self) -> None:
        super().setUp()
        self.artifacts()
        self.enterContext(patch.dict(os.environ, HOME=self.tmp.name))
        self.document = Path(self.tmp.name) / '.agents/skills/sample/SKILL.md'
        self.document.parent.mkdir(parents=True)
        self.document.write_text('compare the fixture against an independent oracle\n')
        self.pin = hashlib.sha256(self.document.read_bytes()).hexdigest()
        self.registry = Path(self.tmp.name) / '.config/openspec/bridge-skills.tsv'
        self.registry.parent.mkdir(parents=True)
        self.registry.write_text(f'global:sample\t{self.pin}\texecutor,reviewer,qa\n')
        (self.change / 'specs/example/spec.md').write_text(
            '## ADDED Requirements\n### Requirement: Independently bound proof\n'
            'Rule: BR-PROOF\nDecision: approved\n'
            '#### Scenario: Distinct roles\nScenario ID: AC-PROOF-VALID\n'
            '#### Scenario: Replay\nScenario ID: AC-PROOF-INVALID\n'
        )
        self.args = guard.Arguments(command='verify', repo=str(self.repo), change=str(self.change),
                                    base='custom-base', require_coverage=False, require_skills=True)

    def freeze(self, none_role: str, *, writes: str = 'implementation.py, test_counter.py',
               manifest: tuple[str, ...] = ('implementation.py', 'test_counter.py'),
               operation_writes: str | None = None, operation_rules: bool = True,
               operation_characterization: bool = False) -> str:
        roles = ('executor', 'reviewer', 'qa')
        (self.change / 'retrospective.md').unlink(missing_ok=True)
        (self.repo / 'test_counter.py').write_text('assert 3 == 3\n')
        if operation_characterization:
            (self.repo / 'test_unchanged.py').write_text('assert 9 == 9\n')
            manifest = (*manifest, 'test_unchanged.py')
        (self.change / 'candidate-manifest.json').write_text(json.dumps({
            'paths': [{'path': path, 'state': 'present'} for path in manifest],
        }))
        rule_fields = (
            'Rule scenario: BR-PROOF => AC-PROOF-VALID\n'
            'Rule scenario: BR-PROOF => AC-PROOF-INVALID\nRule readiness: ready\n'
        )
        skill_fields = ''.join(f'- Skills {role}: {"none" if role == none_role else "global:sample"}\n'
                               for role in roles)
        operation_plan = ''
        if operation_writes is not None:
            (self.change / 'tasks.md').write_text('- [X] 1.1 Implement rehearsal\n- [X] 1.2 Exercise operation\n')
            operation_plan = (microcontract('1.2', writes=operation_writes, parents='1.1',
                                            needs='1.1 => output-1.1')
                              + ('- Test evidence: characterization\n' if operation_characterization else '')
                              + (rule_fields if operation_rules else '') + skill_fields)
        (self.change / 'plan.md').write_text(
            MARKER + 'Bridge rule contract: 1\nBridge skill contract: 1\n'
            + microcontract('1.1', writes=writes) + rule_fields + skill_fields + operation_plan
        )
        code, report = self.run_guard('candidate')
        self.assertEqual(code, 0, report)
        candidate = report['candidate']
        evidence = self.verdict(candidate)
        policy_tests = [
            {'rule': 'BR-PROOF', 'scenario': scenario, 'proof': 'policy_test'}
            for scenario in ('AC-PROOF-VALID', 'AC-PROOF-INVALID')
        ]
        rehearsal = evidence['tasks'][0]
        rehearsal['rule_scenarios'] = policy_tests
        if operation_writes is not None:
            rehearsal['red']['command'] = 'fixture-rehearsal --owner-task 1.1'
            rehearsal['green']['command'] = 'fixture-rehearsal --owner-task 1.1'
            # The structural format still requires rehearsal summaries, not live commands.
            structural: dict[str, object] = {**rehearsal, 'id': '1.2', 'plan': '1.2'}
            if not operation_rules:
                del structural['rule_scenarios']
            if operation_characterization:
                check = {'command': 'fixture-check-unchanged', 'outcome': 'passed', 'details': 'all checks passed'}
                structural = {'id': '1.2', 'plan': '1.2', 'characterization': {
                    'base': self.git('rev-parse', 'HEAD'), 'baseline': check, 'candidate': check,
                }}
                report = {**evidence, 'tasks': [rehearsal, structural], 'review': {
                    **evidence['review'], 'characterization_tasks': ['1.2'],
                }}
            else:
                report = {**evidence, 'tasks': [rehearsal, structural]}
            (self.change / 'evidence.json').write_text(json.dumps(report))
        else:
            (self.change / 'evidence.json').write_text(json.dumps(evidence))
        return candidate

    def proof_fixture(self, none_role: str = 'qa', *, writes: str = 'implementation.py, test_counter.py',
                      manifest: tuple[str, ...] = ('implementation.py', 'test_counter.py'),
                      operation_writes: str | None = None, operation_rules: bool = True,
                      operation_characterization: bool = False,
                      ) -> tuple[proof.Expected, proof.Observed]:
        candidate = self.freeze(none_role, writes=writes, manifest=manifest, operation_writes=operation_writes,
                                operation_rules=operation_rules, operation_characterization=operation_characterization)
        binding = proof.Candidate(self.repo, self.change, '1' * 64, 'round-3',
                                  candidate, self.git('rev-parse', 'HEAD'))
        preflight = proof.Preflight('grant-23', True, True, 'ok', binding.revision, '2' * 64,
                                   self.file_hash('candidate-manifest.json'),
                                   (proof.Disposition('implementation.py', 'owner', 'approved', 'prior-1'),))
        verify = command('verify', '--candidate', candidate, output='overall PASS')
        argv = ('python3', '-m', 'unittest', 'test_counter')
        tests = proof.TestProof('red_green', command(*argv, output='expected 3, got 0', red=True),
                                command(*argv, output='observed count 3'), 'test_counter.py', 'implementation.py')
        roles: tuple[proof.Role, ...] = ('executor', 'reviewer', 'qa')
        assignments = tuple(proof.Assignment(f'assign-{role}', binding, '1.1', role,
                                             f'actor-{role}', f'session-{role}') for role in roles)
        lifecycle = proof.Assignment('assign-lifecycle', binding, None, 'verifier', 'verifier', 'session-lifecycle')
        exercise = command('check', 'skill-exercise', output='oracle matched')
        role_proofs = tuple(proof.RoleProof(
            assignment, () if assignment.role == none_role else (proof.Skill('global:sample', self.pin, True, exercise),),
            'No specialist needed for this assigned result.' if assignment.role == none_role else None,
            command('check', assignment.role, output=f'{assignment.role} result matched'),
            tests if assignment.role == 'executor' else None,
        ) for assignment in assignments)
        expected = proof.Expected(binding, preflight, role_proofs, lifecycle, verify,
                                  (self.file_hash('verify.md'), self.file_hash('evidence.json')),
                                  hashlib.sha256(RETROSPECTIVE).hexdigest(), 'first-verify-call',
                                  ('implementation.py',))
        return expected, self.observations(expected)

    def file_hash(self, name: str) -> str:
        return hashlib.sha256((self.change / name).read_bytes()).hexdigest()

    def observations(self, expected: proof.Expected) -> proof.Observed:
        events: list[proof.Event] = []

        def event(assignment: proof.Assignment, kind: proof.Kind, source: proof.Source,
                  detail: tuple[str, ...] = (), executed: proof.Command | None = None) -> None:
            order = 3 * (len(events) + 1)
            call_id = expected.first_call_id if kind == 'verify' else f'call-{order}'
            completion = None if executed is None else proof.Completion(
                proof.Call(call_id, assignment, order - 1, executed.argv), call_id, True, executed.result)
            events.append(proof.Event(f'event-{order}', order, assignment, kind, source, detail, completion))

        lifecycle = expected.verifier
        event(lifecycle, 'preflight', 'coordinator', (expected.preflight.snapshot,))
        event(lifecycle, 'assignment', 'coordinator')
        frozen = False
        for role in sorted(expected.roles, key=lambda role: role.assignment.role != 'executor'):
            assignment = role.assignment
            if assignment.role != 'executor' and not frozen:
                event(lifecycle, 'freeze', 'coordinator', (expected.candidate.candidate,))
                frozen = True
            event(assignment, 'assignment', 'coordinator')
            for skill in role.skills:
                detail = (skill.id, skill.sha256)
                event(assignment, 'delivery', 'coordinator', detail)
                event(assignment, 'load', 'native', detail)
                if skill.invocation_required:
                    event(assignment, 'invoke', 'native', detail)
                event(assignment, 'exercise', 'nested', detail, skill.exercise)
            if (external := role.external) is not None:
                scope = (external.grant, external.task, external.operation, external.target, external.revision,
                         *(part for pair in external.rule_scenarios for part in pair))
                event(assignment, 'external_approval', 'coordinator', scope)
                event(assignment, 'external_action', 'nested', scope, external.action)
                event(assignment, 'external_readback', 'nested', scope, external.readback)
            if (tests := role.tests) is not None:
                if tests.mode == 'characterization':
                    event(assignment, 'baseline', 'nested', (expected.preflight.base,), tests.before)
                    event(assignment, 'characterization', 'nested', (expected.candidate.candidate,), tests.after)
                else:
                    assert tests.test_path is not None and tests.implementation_path is not None
                    event(assignment, 'test_edit', 'coordinator', (tests.test_path,))
                    event(assignment, 'red', 'nested', executed=tests.before)
                    event(assignment, 'production_edit', 'coordinator', (tests.implementation_path,))
                    event(assignment, 'green', 'nested', executed=tests.after)
            event(assignment, 'result', 'nested', executed=role.outcome)
        event(lifecycle, 'verify', 'nested', expected.report_sha256, expected.verify)
        assert expected.retrospective_sha256 is not None
        event(lifecycle, 'retrospective', 'coordinator', (expected.retrospective_sha256,))
        event(lifecycle, 'reverify', 'nested', expected.report_sha256, expected.verify)
        return proof.Observed(expected.preflight, tuple(events))

    def external_fixture(self, *, writes: str = 'none', rules: bool = True,
                         characterization: bool = False) -> tuple[proof.Expected, proof.Observed]:
        expected, _ = self.proof_fixture(operation_writes=writes, operation_rules=rules,
                                         operation_characterization=characterization)
        target, revision = 'fixture:approved-target', '7' * 40
        external = proof.ExternalProof(
            'fixture-external-grant', '1.2', 'fixture-transition', target, revision, EXTERNAL_RULES,
            command('fixture-transition', target, revision, output='approved transition completed'),
            command('fixture-readback', target, output=f'revision {revision}; expected state present'),
        )
        roles: list[proof.RoleProof] = []
        for role in expected.roles:
            assignment = replace(role.assignment, id=f'{role.assignment.id}-operation', task='1.2',
                                 session=f'{role.assignment.session}-operation')
            if assignment.role == 'executor':
                roles.append(replace(role, assignment=assignment, tests=None, external=external))
            else:
                roles.append(replace(role, assignment=assignment))
        expected = replace(expected, roles=(*expected.roles, *roles))
        return expected, self.observations(expected)

    def external_rejected(self, expected: proof.Expected, observed: proof.Observed, reason: str, *,
                          used: frozenset[str] = frozenset()) -> None:
        with self.assertRaises(guard.KnownContract) as error:
            self.first(expected, observed, used=used)
        self.assertEqual(error.exception.reason, reason)

    def external_role(self, expected: proof.Expected) -> proof.RoleProof:
        return next(role for role in expected.roles if role.assignment.task == '1.2'
                    and role.assignment.role == 'executor')

    def with_external_role(self, expected: proof.Expected, executor: proof.RoleProof) -> proof.Expected:
        return replace(expected, roles=tuple(executor if role.assignment == executor.assignment else role
                                             for role in expected.roles))

    def verify(self, expected: proof.Expected, observed: proof.Observed,
               used: frozenset[str] = frozenset()) -> guard.GuardReport:
        prepared = self.first(expected, observed, used=used)
        receipt = prepared['portable_first_pass']
        self.assertIsInstance(receipt, guard.PortableFirstPass)
        assert isinstance(receipt, guard.PortableFirstPass)
        path = self.change / 'retrospective.md'
        path.write_bytes(RETROSPECTIVE)
        try:
            return self.final(expected, observed, receipt, used=used)
        finally:
            path.unlink()

    def preparing(self, expected: proof.Expected, observed: proof.Observed) -> tuple[proof.Expected, proof.Observed]:
        return replace(expected, retrospective_sha256=None), replace(observed, events=tuple(
            event for event in observed.events if event.kind not in ('verify', 'retrospective', 'reverify')))

    def first(self, expected: proof.Expected, observed: proof.Observed, *,
              used: frozenset[str] = frozenset()) -> guard.GuardReport:
        first, preparation = self.preparing(expected, observed)
        return guard.run(self.args, portable_phase='first', portable_receipts=lambda context:
                         proof.validate(context, first, preparation, used_ids=used).approval())

    def final(self, expected: proof.Expected, observed: proof.Observed, first_pass: guard.PortableFirstPass, *,
              used: frozenset[str] = frozenset()) -> guard.GuardReport:
        return guard.run(self.args, portable_phase='final', portable_first_pass=first_pass,
                         portable_receipts=lambda context: proof.validate(
                             context, expected, observed, used_ids=used, first_pass=first_pass).approval())

    def context(self, expected: proof.Expected, *, characterize: bool = False) -> guard.PortableContext:
        binding = expected.candidate
        skills = tuple((role.assignment.role, tuple(skill.id for skill in role.skills)) for role in expected.roles)
        pins = tuple((role, tuple((key, self.pin) for key in keys)) for role, keys in skills)
        return guard.PortableContext(binding.root, binding.change, expected.preflight.base, binding.revision,
                                     binding.candidate, expected.preflight.manifest_sha256,
                                     (guard.PortableTask('1.1', skills, characterize,
                                                         ('implementation.py', 'test_counter.py'), pins),),
                                     expected.report_sha256, None, True, 'first',
                                     (('implementation.py', 'present'), ('test_counter.py', 'present')), ())

    def rejected(self, expected: proof.Expected, observed: proof.Observed, reason: str, *,
                 used: frozenset[str] = frozenset()) -> None:
        prepared, preparation = self.preparing(expected, observed)
        with self.assertRaises(proof.Rejected) as error:
            proof.validate(self.context(expected), prepared, preparation, used_ids=used)
        self.assertEqual(error.exception.reason, reason)

    def test_ac_proof_valid_accepts_justified_none_without_dropping_role(self) -> None:
        for role in ('executor', 'reviewer', 'qa'):
            with self.subTest(role=role):
                expected, observed = self.proof_fixture(role)
                report = self.verify(expected, observed)
                self.assertEqual(report['candidate'], expected.candidate.candidate)
                self.assertEqual(report['portable_evidence'], 'pass')
                result = next(event for event in observed.events
                              if event.assignment.role == role and event.kind == 'result')
                incomplete = replace(observed, events=tuple(event for event in observed.events if event != result))
                self.rejected(expected, incomplete, 'missing_result')
                with self.assertRaisesRegex(guard.KnownContract, '^missing_result$'):
                    self.verify(expected, incomplete)

    def test_none_requires_rationale_and_cannot_replace_declared_skill(self) -> None:
        expected, observed = self.proof_fixture()
        executor, reviewer, qa = expected.roles
        self.rejected(replace(expected, roles=(executor, reviewer, replace(qa, none_reason='  '))),
                      observed, 'none_rationale')
        context = self.context(expected)
        contradictory = replace(expected, roles=(replace(executor, skills=(), none_reason='claimed none'),
                                                reviewer, qa))
        first, preparation = self.preparing(contradictory, observed)
        with self.assertRaisesRegex(proof.Rejected, '^skill_declaration$'):
            proof.validate(context, first, preparation, used_ids=frozenset())

    def test_ac_proof_invalid_rejects_digest_only_receipts(self) -> None:
        self.freeze('qa')

        def digests(_root: Path, _change: Path, _candidate: str,
                    _plan: guard.SkillPlan) -> dict[tuple[str, str], str]:
            return {('1.1', 'executor'): 'a' * 64, ('1.1', 'reviewer'): 'b' * 64}

        with self.assertRaisesRegex(guard.KnownContract, 'portable'):
            guard.run(self.args, receipts=digests)
        status, report = self.run_guard('verify')
        self.assertEqual(status, 1)
        self.assertIn('portable receipts', report['message'])

    def test_invocation_and_load_need_distinct_ordered_native_observation(self) -> None:
        expected, observed = self.proof_fixture()
        invoke = next(event for event in observed.events if event.kind == 'invoke')
        load = next(event for event in observed.events if event.kind == 'load')
        exercise = next(event for event in observed.events if event.kind == 'exercise')
        for target, source, reason in (
            (invoke, 'read', 'unsupported_invoke'),
            (load, 'coordinator', 'unsupported_load'),
            (exercise, 'worker', 'unsupported_exercise'),
        ):
            with self.subTest(reason=reason):
                self.rejected(expected, change_event(observed, target, source=source), reason)
        reversed_events = tuple(sorted((replace(item, order=invoke.order) if item == load
                                        else replace(item, order=load.order) if item == invoke
                                        else item for item in observed.events), key=lambda item: item.order))
        self.rejected(expected, replace(observed, events=reversed_events), 'order')

    def test_assigned_invocation_without_native_observation_holds(self) -> None:
        expected, observed = self.proof_fixture()
        invocation = next(event for event in observed.events if event.kind == 'invoke')
        without = replace(observed, events=tuple(item for item in observed.events if item != invocation))
        self.rejected(expected, without, 'missing_invoke')
        executor, *others = expected.roles
        optional = replace(executor, skills=(replace(executor.skills[0], invocation_required=False),))
        plan = replace(expected, roles=(optional, *others))
        self.assertEqual(self.verify(plan, self.observations(plan))['portable_evidence'], 'pass')

    def test_review_cannot_reuse_author_or_session(self) -> None:
        expected, observed = self.proof_fixture()
        executor, reviewer, qa = expected.roles
        for modified in (replace(reviewer.assignment, actor=executor.assignment.actor),
                         replace(reviewer.assignment, session=executor.assignment.session)):
            with self.subTest(modified=modified):
                self.rejected(replace(expected, roles=(executor, replace(reviewer, assignment=modified), qa)),
                              observed, 'independence')

    def test_changed_assignment_bindings_do_not_supply_proof(self) -> None:
        expected, observed = self.proof_fixture()
        result = next(event for event in observed.events if event.kind == 'green')
        assignment = result.assignment
        binding = assignment.candidate
        for altered in (replace(assignment, actor='other'), replace(assignment, session='other'),
                        replace(assignment, role='qa'), replace(assignment, task='1.2'),
                        replace(assignment, candidate=replace(binding, round='round-2')),
                        replace(assignment, candidate=replace(binding, candidate='3' * 64)),
                        replace(assignment, candidate=replace(binding, revision='4' * 40)),
                        replace(assignment, candidate=replace(binding, snapshot='5' * 64))):
            with self.subTest(altered=altered):
                self.rejected(expected, change_event(observed, result, assignment=altered), 'assignment')
        self.rejected(expected, change_event(observed, result, assignment=replace(assignment, id='other')),
                      'missing_green')

    def test_nested_completion_must_match_call_and_independent_oracle(self) -> None:
        expected, observed = self.proof_fixture()
        event = next(event for event in observed.events if event.kind == 'red')
        executed = event.completion
        assert executed is not None
        for updates, reason in (
            ({'source': 'outer'}, 'unsupported_red'),
            ({'completion': None}, 'incomplete_command'),
            ({'completion': replace(executed, completed=False)}, 'incomplete_command'),
            ({'completion': replace(executed, call_id='another-call')}, 'correlation'),
            ({'completion': replace(executed, call=replace(executed.call, argv=('different',)))}, 'command'),
            ({'completion': replace(executed, result=replace(executed.result, output='self report'))}, 'result'),
            ({'completion': replace(executed, result=replace(executed.result, errors=1))}, 'result'),
        ):
            with self.subTest(reason=reason):
                self.rejected(expected, change_event(observed, event, **updates), reason)

    def test_red_must_precede_production_and_green_use_same_argv(self) -> None:
        expected, observed = self.proof_fixture()
        red = next(event for event in observed.events if event.kind == 'red')
        production = next(event for event in observed.events if event.kind == 'production_edit')
        misplaced = replace(production, order=red.order - 2)
        reordered = tuple(sorted((misplaced if event == production else event for event in observed.events),
                                 key=lambda event: event.order))
        self.rejected(expected, replace(observed, events=reordered), 'order')
        green = next(event for event in observed.events if event.kind == 'green')
        completed = green.completion
        assert completed is not None
        self.rejected(expected, change_event(observed, green, completion=replace(
            completed, call=replace(completed.call, argv=('test-but-with-a-different-command',)))), 'command')

    def test_characterization_requires_eligible_task_and_same_passing_check(self) -> None:
        expected, _ = self.proof_fixture()
        executor, *others = expected.roles
        check = command('check', 'unchanged', output='unchanged behavior')
        characterization = proof.TestProof('characterization', check, check)
        updated = replace(expected, roles=(replace(executor, tests=characterization), *others))
        observed = self.observations(updated)
        self.rejected(updated, observed, 'test_proof')
        context = self.context(updated, characterize=True)
        first, preparation = self.preparing(updated, observed)
        self.assertTrue(proof.validate(context, first, preparation, used_ids=frozenset()).ids)
        changed = replace(characterization, after=command('check', 'unchanged', output='changed'))
        with self.assertRaisesRegex(proof.Rejected, '^characterization$'):
            proof.validate(context, replace(first, roles=(replace(executor, tests=changed), *others)),
                           preparation, used_ids=frozenset())

    def test_preflight_matches_grant_base_manifest_and_owner_dispositions(self) -> None:
        expected, observed = self.proof_fixture()
        for modified in (
            replace(observed.preflight, authorized=False),
            replace(observed.preflight, grant='different'),
            replace(observed.preflight, base='5' * 40),
            replace(observed.preflight, manifest_sha256='5' * 64),
            replace(observed.preflight, dispositions=()),
            replace(observed.preflight, strict=False),
        ):
            with self.subTest(modified=modified):
                self.rejected(expected, replace(observed, preflight=modified), 'preflight')

    def test_replay_is_rejected_across_calls_and_within_one_candidate(self) -> None:
        expected, observed = self.proof_fixture()
        first, preparation = self.preparing(expected, observed)
        accepted = proof.validate(self.context(expected), first, preparation, used_ids=frozenset())
        self.rejected(expected, observed, 'replay', used=accepted.ids)
        self.rejected(expected, change_event(observed, preparation.events[-1], id=observed.events[0].id), 'replay')

    def test_first_verify_must_precede_retrospective_and_reverify_must_agree(self) -> None:
        expected, observed = self.proof_fixture()
        verify, retrospective, reverify = observed.events[-3:]
        first_pass = self.first(expected, observed)['portable_first_pass']
        assert isinstance(first_pass, guard.PortableFirstPass)
        (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
        with self.assertRaisesRegex(guard.KnownContract, '^missing_verify$'):
            self.final(expected, replace(observed, events=tuple(event for event in observed.events if event != verify)),
                       first_pass)
        early = replace(retrospective, order=verify.order - 2)
        reordered = (*observed.events[:-3], early, verify, reverify)
        with self.assertRaisesRegex(guard.KnownContract, '^order$'):
            self.final(expected, replace(observed, events=reordered), first_pass)
        assert reverify.completion is not None
        with self.assertRaisesRegex(guard.KnownContract, '^result$'):
            self.final(expected, change_event(observed, reverify, completion=replace(
                reverify.completion, result=replace(reverify.completion.result, output='overall FAIL'))), first_pass)

    def test_guard_rereads_candidate_and_retrospective_after_callback(self) -> None:
        for path in ('implementation.py', 'retrospective.md'):
            with self.subTest(path=path):
                expected, observed = self.proof_fixture()
                first_pass = self.first(expected, observed)['portable_first_pass']
                assert isinstance(first_pass, guard.PortableFirstPass)
                (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
                source = (self.repo if path == 'implementation.py' else self.change) / path
                original = source.read_bytes()

                def drift(context: guard.PortableContext,
                          receipt: guard.PortableFirstPass = first_pass) -> guard.PortableApproval:
                    verdict = proof.validate(context, expected, observed, used_ids=frozenset(), first_pass=receipt)
                    source.write_bytes(b'not the reviewed bytes\n')
                    return verdict.approval()

                try:
                    with self.assertRaises(guard.Invalid):
                        guard.run(self.args, portable_phase='final', portable_first_pass=first_pass,
                                  portable_receipts=drift)
                finally:
                    source.write_bytes(original)

    def test_first_verify_can_pass_without_a_retrospective(self) -> None:
        expected, complete = self.proof_fixture()
        _, preparation = self.preparing(expected, complete)
        report = self.first(expected, preparation)
        self.assertEqual(report.get('portable_evidence'), 'first_pass')
        self.assertFalse((self.change / 'retrospective.md').exists())
        first_pass = report['portable_first_pass']
        assert isinstance(first_pass, guard.PortableFirstPass)
        with self.assertRaisesRegex(guard.KnownContract, '^portable_phase$'):
            self.final(expected, preparation, first_pass)
        (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
        observed = self.observations(expected)
        self.assertEqual(self.final(expected, observed, first_pass)['portable_evidence'], 'pass')

    def test_first_verify_refuses_early_or_concurrently_created_retrospective(self) -> None:
        expected, observed = self.proof_fixture()
        path = self.change / 'retrospective.md'
        for early in (b'', RETROSPECTIVE):
            with self.subTest(early=early):
                path.write_bytes(early)
                with self.assertRaisesRegex(guard.KnownContract, '^portable_phase$'):
                    self.first(expected, observed)
        path.unlink()
        first, preparation = self.preparing(expected, observed)

        def drift(context: guard.PortableContext) -> guard.PortableApproval:
            result = proof.validate(context, first, preparation, used_ids=frozenset())
            path.write_bytes(RETROSPECTIVE)
            return result.approval()

        with self.assertRaises(guard.Invalid):
            guard.run(self.args, portable_phase='first', portable_receipts=drift)

    def test_final_verify_needs_exact_first_proof_not_a_passing_alternate_attempt(self) -> None:
        expected, observed = self.proof_fixture()
        first = self.first(expected, observed)['portable_first_pass']
        assert isinstance(first, guard.PortableFirstPass)
        (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
        with self.assertRaisesRegex(guard.KnownContract, '^portable_phase$'):
            guard.run(self.args, portable_phase='final', portable_receipts=lambda _: ('4' * 64, 'other'))
        for binding in (replace(expected.candidate, round='other-round'),
                        replace(expected.candidate, snapshot='4' * 64)):
            roles = tuple(replace(role, assignment=replace(role.assignment, candidate=binding))
                          for role in expected.roles)
            altered = replace(expected, candidate=binding, roles=roles,
                              verifier=replace(expected.verifier, candidate=binding))
            with self.subTest(binding=binding), self.assertRaisesRegex(guard.KnownContract, '^first_proof$'):
                self.final(altered, self.observations(altered), first)

        verify = observed.events[-3]
        assert verify.completion is not None
        foreign = replace(verify.completion, call_id='another-attempt',
                          call=replace(verify.completion.call, id='another-attempt'))
        with self.assertRaisesRegex(guard.KnownContract, '^first_proof$'):
            self.final(expected, change_event(observed, verify, completion=foreign), first)
        with self.assertRaisesRegex(guard.KnownContract, '^replay$'):
            self.final(expected, observed, first, used=frozenset((first.call_id,)))

        prefix = observed.events[0]
        with self.assertRaisesRegex(guard.KnownContract, '^first_proof$'):
            self.final(expected, change_event(observed, prefix, id='different-preflight-event'), first)
        report = self.change / 'verify.md'
        report.write_bytes(report.read_bytes() + b'\n')
        with self.assertRaisesRegex(guard.KnownContract, '^first_proof$'):
            self.final(expected, observed, first)

    def test_wrong_skill_pin_is_not_an_independent_load(self) -> None:
        expected, _ = self.proof_fixture()
        executor, *others = expected.roles
        impostor = replace(executor, skills=(replace(executor.skills[0], sha256='3' * 64),))
        updated = replace(expected, roles=(impostor, *others))
        with self.assertRaises(guard.Invalid):
            self.verify(updated, self.observations(updated))

    def test_mapped_skill_is_bound_in_first_and_final_receipts(self) -> None:
        external = Path(self.tmp.name) / 'Projects/library/skills/sample/SKILL.md'
        external.parent.mkdir(parents=True)
        self.document.rename(external)
        control = self.registry.parent / 'bridge-library-root'
        control.write_text('Projects/library\n')
        control.chmod(0o600)
        expected, observed = self.proof_fixture()
        try:
            report = self.verify(expected, observed)
        except guard.KnownContract as error:
            self.fail(f'mapped receipt rejected: {error.reason}')
        self.assertEqual(report['portable_evidence'], 'pass')
        self.assertEqual(report['candidate'], expected.candidate.candidate)
        self.assertNotIn(str(external.parent.parent.parent), repr(report))

    def test_mapped_skill_drift_rejects_valid_legacy_decoy(self) -> None:
        external = Path(self.tmp.name) / 'Projects/library/skills/sample/SKILL.md'
        external.parent.mkdir(parents=True)
        external.write_bytes(self.document.read_bytes())
        control = self.registry.parent / 'bridge-library-root'
        control.write_text('Projects/library\n')
        control.chmod(0o600)
        expected, observed = self.proof_fixture()
        first, preparation = self.preparing(expected, observed)
        called = False

        def drift(context: guard.PortableContext) -> guard.PortableApproval:
            nonlocal called
            approval = proof.validate(context, first, preparation, used_ids=frozenset()).approval()
            called = True
            external.write_bytes(b'drifted mapped document\n')
            return approval

        with self.assertRaises(guard.Invalid):
            guard.run(self.args, portable_phase='first', portable_receipts=drift)
        self.assertTrue(called)

    def test_mapping_changes_during_independent_read_are_rejected(self) -> None:
        import skill_contract

        control = self.registry.parent / 'bridge-library-root'
        for name in ('first', 'second'):
            doc = Path(self.tmp.name) / 'Projects' / name / 'skills/sample/SKILL.md'
            doc.parent.mkdir(parents=True)
            doc.write_bytes(self.document.read_bytes())
        control.write_text('Projects/first\n')
        control.chmod(0o600)
        original = skill_contract.validate

        def remap(plan: guard.SkillPlan) -> None:
            original(plan)
            control.write_text('Projects/second\n')

        assignments: guard.SkillPlan = {'1.1': {'executor': ('global:sample',),
                                               'reviewer': (), 'qa': ()}}
        with patch.object(skill_contract, 'validate', side_effect=remap):
            with self.assertRaisesRegex(guard.KnownContract, '^skill_pin$'):
                guard.portable_skill_pins(assignments)

    def test_repinning_registry_and_document_during_callback_is_drift(self) -> None:
        expected, observed = self.proof_fixture()
        first, preparation = self.preparing(expected, observed)
        called = False

        def change_skill(context: guard.PortableContext) -> guard.PortableApproval:
            nonlocal called
            result = proof.validate(context, first, preparation, used_ids=frozenset())
            called = True
            raw = b'a different locally permitted body\n'
            self.document.write_bytes(raw)
            self.registry.write_text(f'global:sample\t{hashlib.sha256(raw).hexdigest()}\texecutor,reviewer,qa\n')
            return result.approval()

        with self.assertRaises(guard.Invalid):
            guard.run(self.args, portable_phase='first', portable_receipts=change_skill)
        self.assertTrue(called)

    def test_both_edit_paths_must_be_declared_and_covered(self) -> None:
        for scope in ({'writes': 'implementation.py'}, {'manifest': ('implementation.py',)}):
            with self.subTest(scope=scope):
                if 'writes' in scope:
                    expected, observed = self.proof_fixture(writes=str(scope['writes']))
                else:
                    expected, observed = self.proof_fixture(manifest=('implementation.py',))
                with self.assertRaisesRegex(guard.KnownContract, '^test_scope$'):
                    self.verify(expected, observed)
        expected, observed = self.proof_fixture()
        executor, *others = expected.roles
        assert executor.tests is not None
        outside = replace(executor, tests=replace(executor.tests, implementation_path='outside.py'))
        updated = replace(expected, roles=(outside, *others))
        with self.assertRaisesRegex(guard.KnownContract, '^test_scope$'):
            self.verify(updated, self.observations(updated))
        edit = next(event for event in observed.events if event.kind == 'test_edit')
        self.rejected(expected, change_event(observed, edit, assignment=replace(edit.assignment, task='1.2')),
                      'assignment')

    def test_owner_dispositions_must_affirm_the_exact_required_scope(self) -> None:
        expected, observed = self.proof_fixture()
        owner = expected.preflight.dispositions[0]
        for dispositions in (
            (replace(owner, decision='hold'),), (replace(owner, decision='blocked'),),
            (replace(owner, path='unrelated.py'),), (),
            (owner, replace(owner, path='test_counter.py')),
            (owner, replace(owner, path='unrelated.py')),
        ):
            with self.subTest(dispositions=dispositions):
                preflight = replace(expected.preflight, dispositions=dispositions)
                with self.assertRaises(guard.Invalid):
                    self.verify(replace(expected, preflight=preflight), replace(observed, preflight=preflight))
        preflight = replace(expected.preflight, dispositions=())
        empty = replace(expected, preflight=preflight, owner_scope=())
        self.assertEqual(self.verify(empty, replace(observed, preflight=preflight))['portable_evidence'], 'pass')
        prepared, preparation = self.preparing(empty, replace(observed, preflight=preflight))
        scoped = self.context(empty)._replace(disposition_paths=('implementation.py',))
        with self.assertRaisesRegex(proof.Rejected, '^dispositions$'):
            proof.validate(scoped, prepared, preparation, used_ids=frozenset())

    def test_guard_reports_specific_unsupported_invocation(self) -> None:
        expected, observed = self.proof_fixture()
        invocation = next(event for event in observed.events if event.kind == 'invoke')
        with self.assertRaises(guard.KnownContract) as error:
            self.verify(expected, change_event(observed, invocation, source='read'))
        self.assertEqual(error.exception.reason, 'unsupported_invoke')

    def test_guard_does_not_forward_unlisted_callback_text(self) -> None:
        self.proof_fixture()

        def error(_context: guard.PortableContext) -> guard.PortableApproval:
            raise ValueError('unsupported_invoke with private session arguments')

        with self.assertRaisesRegex(guard.KnownContract, '^portable_receipts$'):
            guard.run(self.args, portable_phase='first', portable_receipts=error)

    def test_both_verify_phases_bound_unexpected_callback_exceptions(self) -> None:
        expected, observed = self.proof_fixture()
        first_pass = self.first(expected, observed)['portable_first_pass']
        assert isinstance(first_pass, guard.PortableFirstPass)
        private = 'synthetic-private-callback-detail'

        phases: tuple[guard.PortablePhase, ...] = ('first', 'final')
        for phase in phases:
            receipt = None
            if phase == 'final':
                (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
                receipt = first_pass
            for kind in (RuntimeError, LookupError, AttributeError, AssertionError):
                with self.subTest(phase=phase, kind=kind.__name__):
                    def fail(_context: guard.PortableContext, error: type[Exception] = kind) -> guard.PortableApproval:
                        raise error(private)

                    try:
                        guard.run(self.args, portable_phase=phase, portable_first_pass=receipt,
                                  portable_receipts=fail)
                    except Exception as error:
                        rendered = ''.join(traceback.format_exception(error))
                        self.assertNotIn(private, rendered)
                        self.assertIsInstance(error, guard.KnownContract)
                        self.assertEqual(str(error), 'portable_receipts')
                    else:
                        self.fail('callback error did not hold verification')

    def test_portable_callback_diagnostics_keep_codes_and_process_control_separate(self) -> None:
        expected, observed = self.proof_fixture()
        first_pass = self.first(expected, observed)['portable_first_pass']
        assert isinstance(first_pass, guard.PortableFirstPass)

        phases: tuple[guard.PortablePhase, ...] = ('first', 'final')
        for phase in phases:
            receipt = None
            if phase == 'final':
                (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
                receipt = first_pass
            for thrown, raised, reason in (
                (proof.Rejected, guard.KnownContract, 'unsupported_invoke'),
                (RuntimeError, guard.KnownContract, 'portable_receipts'),
                (KeyboardInterrupt, KeyboardInterrupt, 'unsupported_invoke'),
                (SystemExit, SystemExit, 'unsupported_invoke'),
            ):
                with self.subTest(phase=phase, thrown=thrown.__name__):
                    def fail(_context: guard.PortableContext,
                             error: type[BaseException] = thrown) -> guard.PortableApproval:
                        raise error('unsupported_invoke')

                    try:
                        guard.run(self.args, portable_phase=phase, portable_first_pass=receipt,
                                  portable_receipts=fail)
                    except (Exception, KeyboardInterrupt, SystemExit) as error:
                        self.assertIsInstance(error, raised)
                        self.assertEqual(str(error), reason)
                    else:
                        self.fail('callback error did not hold verification')

    def test_optional_invocation_accepts_native_but_not_weak_or_misordered_event(self) -> None:
        expected, observed = self.proof_fixture()
        executor, *others = expected.roles
        optional = replace(executor, skills=(replace(executor.skills[0], invocation_required=False),))
        updated = replace(expected, roles=(optional, *others))
        try:
            report = self.verify(updated, observed)
        except guard.Invalid:
            report = {}
        self.assertEqual(report.get('portable_evidence'), 'pass')
        invocation = next(event for event in observed.events
                          if event.kind == 'invoke' and event.assignment.role == 'executor')
        load = next(event for event in observed.events
                    if event.kind == 'load' and event.assignment.role == 'executor')
        with self.assertRaises(guard.Invalid):
            self.verify(updated, change_event(observed, invocation, source='read'))
        shifted = replace(invocation, order=load.order - 1)
        misordered = tuple(sorted((shifted if event == invocation else event for event in observed.events),
                                  key=lambda event: event.order))
        with self.assertRaises(guard.Invalid):
            self.verify(updated, replace(observed, events=misordered))

    def test_ac_proof_valid_external_executor_completes_git_backed_first_and_final(self) -> None:
        expected, observed = self.external_fixture()
        try:
            report = self.first(expected, observed)
        except guard.KnownContract as error:
            self.fail(f'authorized no-write executor did not reach first Verify: {error.reason}')
        self.assertEqual(report.get('portable_evidence'), 'first_pass')
        receipt = report.get('portable_first_pass')
        self.assertIsInstance(receipt, guard.PortableFirstPass)
        assert isinstance(receipt, guard.PortableFirstPass)
        path = self.change / 'retrospective.md'
        self.assertFalse(path.exists())
        path.write_bytes(RETROSPECTIVE)
        final = self.final(expected, observed, receipt)
        self.assertEqual(final.get('portable_evidence'), 'pass')
        self.assertEqual(final.get('candidate'), expected.candidate.candidate)

    def test_ac_proof_invalid_external_requires_separate_authority(self) -> None:
        expected, observed = self.external_fixture()
        executor = self.external_role(expected)
        external = executor.external
        assert external is not None
        approval = next(event for event in observed.events if event.kind == 'external_approval')
        absent = replace(observed, events=tuple(event for event in observed.events if event != approval))
        with self.subTest(authority='absent'):
            self.external_rejected(expected, absent, 'missing_external_approval')
        with self.subTest(authority='self-report'):
            self.external_rejected(expected, change_event(observed, approval, source='worker'),
                                   'unsupported_external_approval')
        for grant in ('', expected.preflight.grant):
            with self.subTest(authority=grant):
                changed = self.with_external_role(expected, replace(executor, external=replace(external, grant=grant)))
                self.external_rejected(changed, self.observations(changed), 'external_grant')

    def test_external_scope_requires_exact_task_and_validated_rules(self) -> None:
        expected, observed = self.external_fixture()
        executor = self.external_role(expected)
        external = executor.external
        assert external is not None
        for contrast, changed_proof, reason in (
            ('other task', replace(external, task='1.1'), 'external_scope'),
            ('blank operation', replace(external, operation='  '), 'external_scope'),
            ('blank target', replace(external, target='  '), 'external_scope'),
            ('unresolved revision', replace(external, revision='main'), 'external_scope'),
            ('no expected links', replace(external, rule_scenarios=()), 'external_rules'),
            ('missing link', replace(external, rule_scenarios=EXTERNAL_RULES[:1]), 'external_rules'),
            ('duplicate link', replace(external, rule_scenarios=(*EXTERNAL_RULES, EXTERNAL_RULES[0])), 'external_rules'),
            ('unknown link', replace(external, rule_scenarios=(('BR-WRONG', 'AC-WRONG'),)), 'external_rules'),
        ):
            with self.subTest(contrast=contrast):
                changed = self.with_external_role(expected, replace(executor, external=changed_proof))
                self.external_rejected(changed, self.observations(changed), reason)
        approval = next(event for event in observed.events if event.kind == 'external_approval')
        for index, value in ((0, 'unrelated-grant'), (2, 'different-operation'), (3, 'fixture:other-target'),
                             (4, '8' * 40)):
            with self.subTest(operand=index):
                wrong_scope = (*approval.detail[:index], value, *approval.detail[index + 1:])
                self.external_rejected(expected, change_event(observed, approval, detail=wrong_scope),
                                       'missing_external_approval')
        unlinked, unlinked_events = self.external_fixture(rules=False)
        self.external_rejected(unlinked, unlinked_events, 'external_rules')

    def test_external_scope_rejects_declared_writes_even_if_not_manifested(self) -> None:
        expected, observed = self.external_fixture(writes='not-in-manifest.py')
        self.external_rejected(expected, observed, 'external_scope')

    def test_external_scope_rejects_characterization(self) -> None:
        # The plan parser already bars characterization on rule-linked tasks.
        expected, observed = self.external_fixture(writes='test_unchanged.py', rules=False, characterization=True)
        self.external_rejected(expected, observed, 'external_scope')

    def test_external_executor_cannot_mix_proof_with_rehearsal_edits(self) -> None:
        expected, _ = self.external_fixture()
        executor = self.external_role(expected)
        mixed = self.with_external_role(expected, replace(executor, tests=expected.roles[0].tests))
        self.external_rejected(mixed, self.observations(mixed), 'external_mixed')

    def test_structural_policy_test_reference_cannot_supply_external_receipt(self) -> None:
        expected, _ = self.external_fixture()
        executor = self.external_role(expected)
        rehearsal_only = self.with_external_role(expected, replace(executor, external=None))
        self.external_rejected(rehearsal_only, self.observations(rehearsal_only), 'test_proof')

    def test_external_proof_is_only_for_the_executor(self) -> None:
        expected, _ = self.external_fixture()
        external = self.external_role(expected).external
        reviewer = next(role for role in expected.roles if role.assignment.task == '1.2'
                        and role.assignment.role == 'reviewer')
        wrong_role = replace(expected, roles=tuple(
            replace(role, external=external) if role == reviewer else role for role in expected.roles))
        self.external_rejected(wrong_role, self.observations(wrong_role), 'wrong_role_external')

    def test_external_requires_independent_nested_action_and_readback(self) -> None:
        expected, observed = self.external_fixture()
        action = next(event for event in observed.events if event.kind == 'external_action')
        readback = next(event for event in observed.events if event.kind == 'external_readback')
        assert action.completion is not None and readback.completion is not None
        for contrast, event, updates, reason in (
            ('outer success only', action, {'source': 'outer'}, 'unsupported_external_action'),
            ('self-report', readback, {'source': 'worker'}, 'unsupported_external_readback'),
            ('missing completion', readback, {'completion': None}, 'incomplete_command'),
            ('pending completion', readback, {'completion': replace(readback.completion, completed=False)},
             'incomplete_command'),
            ('action ID reused as readback', readback,
             {'completion': replace(readback.completion, call_id=action.completion.call_id)}, 'correlation'),
            ('wrong target', action, {'completion': replace(action.completion, call=replace(
                action.completion.call, argv=('fixture-transition', 'fixture:other-target', '7' * 40)))}, 'command'),
            ('wrong revision', action, {'completion': replace(action.completion, call=replace(
                action.completion.call, argv=('fixture-transition', 'fixture:approved-target', '8' * 40)))}, 'command'),
            ('failed action', action, {'completion': replace(action.completion, result=proof.Result(1, 'failed'))},
             'result'),
            ('wrong readback', readback, {'completion': replace(readback.completion,
                                                               result=proof.Result(0, 'mismatched state'))}, 'result'),
        ):
            with self.subTest(contrast=contrast):
                self.external_rejected(expected, change_event(observed, event, **updates), reason)
        absent = replace(observed, events=tuple(event for event in observed.events if event != readback))
        self.external_rejected(expected, absent, 'missing_external_readback')

    def test_external_nested_calls_start_after_the_required_predecessor(self) -> None:
        expected, observed = self.external_fixture()
        approval = next(event for event in observed.events if event.kind == 'external_approval')
        load = next(event for event in observed.events if event.kind == 'load' and event.assignment == approval.assignment)
        invocation = next(event for event in observed.events
                          if event.kind == 'invoke' and event.assignment == approval.assignment)
        exercise = next(event for event in observed.events
                        if event.kind == 'exercise' and event.assignment == approval.assignment)
        action = next(event for event in observed.events if event.kind == 'external_action')
        readback = next(event for event in observed.events if event.kind == 'external_readback')
        result = next(event for event in observed.events
                      if event.kind == 'result' and event.assignment == approval.assignment)
        for event, predecessor in (
            (action, approval), (action, load), (action, exercise), (readback, action), (result, readback),
        ):
            with self.subTest(event=event.kind, predecessor=predecessor.kind):
                assert event.completion is not None
                early_start = replace(event.completion.call, order=predecessor.order - 2)
                altered = change_event(observed, event, completion=replace(event.completion, call=early_start))
                self.external_rejected(expected, altered, 'order')

        # Approval may come before exercise, but even then the action must start after exercise.
        assert action.completion is not None
        before_exercise = change_event(observed, approval, order=invocation.order - 2)
        before_exercise = replace(before_exercise, events=tuple(sorted(before_exercise.events,
                                                                      key=lambda event: event.order)))
        self.external_rejected(expected, change_event(before_exercise, action, completion=replace(
            action.completion, call=replace(action.completion.call, order=exercise.order - 2))), 'order')

    def test_external_grant_replay_is_not_hidden_by_fresh_event_and_call_ids(self) -> None:
        expected, observed = self.external_fixture()
        external = self.external_role(expected).external
        assert external is not None
        self.external_rejected(expected, observed, 'replay', used=frozenset((external.grant,)))

    def test_external_final_refuses_substituted_preparation_on_same_candidate(self) -> None:
        expected, observed = self.external_fixture()
        try:
            first = self.first(expected, observed)['portable_first_pass']
        except guard.KnownContract as error:
            self.fail(f'could not establish external first Verify: {error.reason}')
        assert isinstance(first, guard.PortableFirstPass)
        (self.change / 'retrospective.md').write_bytes(RETROSPECTIVE)
        approval = next(event for event in observed.events if event.kind == 'external_approval')
        changed = change_event(observed, approval, id='replacement-external-approval')
        with self.assertRaisesRegex(guard.KnownContract, '^first_proof$'):
            self.final(expected, changed, first)

    def test_external_first_verify_rereads_manifested_bytes_after_callback(self) -> None:
        expected, observed = self.external_fixture()
        first, preparation = self.preparing(expected, observed)
        called = False

        def drift(context: guard.PortableContext) -> guard.PortableApproval:
            nonlocal called
            result = proof.validate(context, first, preparation, used_ids=frozenset())
            called = True
            (self.repo / 'implementation.py').write_bytes(b'drift after reviewing external evidence\n')
            return result.approval()

        with self.assertRaises(guard.Invalid):
            guard.run(self.args, portable_phase='first', portable_receipts=drift)
        self.assertTrue(called, 'the external evidence must pass before the concurrent byte change')
