"""Offline policy contrasts for portable Bridge planning (task 1.1)."""

from dataclasses import replace
import unittest

from bridge import planning as p
from bridge.planning import IntentKind, Operation, Route, TaskProgress, Work


class RouteTest(unittest.TestCase):
    def test_ac_route_light(self) -> None:
        cases: tuple[tuple[IntentKind, Route, Work], ...] = (
            ('question', 'ANSWER', 'read-only'),
            ('diagnosis', 'ANALYZE', 'read-only'),
            ('editorial', 'DIRECT', 'editorial-only'),
            ('change', 'FOCUSED', 'test-first'),
        )
        for kind, route, work in cases:
            with self.subTest(kind=kind):
                result = p.qualify_route(p.Intent(kind, hint='FULL'))
                self.assertEqual((result.route, result.work), (route, work))
                self.assertEqual(result.operation, 'ANALYZE' if kind == 'diagnosis' else None)
                self.assertFalse(result.hint_matches)
                self.assertFalse(result.authorized)
                self.assertFalse(result.setup_required)

    def test_ac_route_full(self) -> None:
        result = p.qualify_route(p.Intent(
            'change', hint='DIRECT', material_effect=True, boundary_change=True,
            unresolved=('who owns the payment limit?',),
        ))
        self.assertEqual((result.route, result.operation, result.work), ('FULL', 'CREATE', 'plan'))
        self.assertEqual(result.required_contrasts, ('at-boundary', 'just-over'))
        self.assertEqual(result.holds, ('who owns the payment limit?',))
        self.assertFalse(result.hint_matches)
        self.assertFalse(result.authorized)
        self.assertEqual(result.stop_at, 'G21')

    def test_policy_checks_risk_reversibility_dependencies_and_project_rules(self) -> None:
        base = p.Intent('editorial', hint='DIRECT')
        for facts in (
            replace(base, risky=True),
            replace(base, reversible=False),
            replace(base, dependent=True),
            replace(base, project_requires_plan=True),
            replace(base, unresolved=('payment policy ambiguity',)),
            replace(base, material_effect=True),
            replace(base, boundary_change=True),
        ):
            with self.subTest(facts=facts):
                self.assertEqual(p.qualify_route(facts).route, 'FULL')
        result = p.qualify_route(p.Intent('change', hint='FOCUSED', mandate_known=False))
        self.assertEqual(result.holds, ('mandate',))
        self.assertFalse(result.authorized)

    def test_ac_route_resume(self) -> None:
        cases: tuple[tuple[Operation, Route, Work], ...] = (
            ('CONTINUE', 'RESUME', 'plan'),
            ('UPDATE', 'RESUME', 'plan'),
            ('ANALYZE', 'ANALYZE', 'read-only'),
            ('REVALIDATE', 'REVALIDATE', 'read-only'),
        )
        for operation, route, work in cases:
            with self.subTest(operation=operation):
                result = p.qualify_route(p.Intent(
                    'change', existing_change=True, operation=operation, hint=route,
                    affected_evidence=('2.1',), missing_inputs=('plan.md',),
                ))
                self.assertEqual((result.route, result.operation, result.work), (route, operation, work))
                self.assertEqual(result.holds, ('plan.md',))
                self.assertEqual(result.invalidate_evidence, ('2.1',) if operation == 'UPDATE' else ())
                self.assertTrue(result.preserve_ids_and_progress)
                self.assertTrue(result.hint_matches)
                self.assertFalse(result.authorized)
        unstated = p.qualify_route(p.Intent('change', existing_change=True, hint='FULL'))
        self.assertEqual(unstated.route, 'RESUME')
        self.assertIn('operation', unstated.holds)
        invalid = p.qualify_route(p.Intent('change', operation='CONTINUE', hint='FULL'))
        self.assertIn('existing_change', invalid.holds)
        self.assertNotEqual(invalid.operation, 'CREATE')
        refused = p.qualify_route(p.Intent('change', existing_change=True, operation='CREATE'))
        self.assertIn('operation', refused.holds)
        readonly = p.qualify_route(p.Intent('diagnosis', existing_change=True, operation='UPDATE'))
        self.assertIn('operation', readonly.holds)
        self.assertEqual(readonly.work, 'read-only')

    def test_sequence_requires_post_draft_resize_and_stops_at_handoff(self) -> None:
        steps = (
            ('G00', 'mandate'), ('G01', 'route'), ('G02', 'authoritative-context'),
            ('G03', 'unknowns'), ('G04', 'acceptance-contrasts'), ('G05', 'decisions'),
            ('G06', 'brainstorm'), ('G07', 'proposal'), ('G08', 'design'),
            ('G09', 'specs'), ('G10', 'rule-scenario-coverage'), ('G11', 'task-index'),
            ('G12', 'microcontracts'), ('G13', 'resize'), ('G14', 'dag-contention'),
            ('G15', 'skills'), ('G16', 'profiles'), ('G17', 'host-compatibility'),
            ('G18', 'structural-checks'), ('G19', 'semantic-checks'),
            ('G20', 'independent-review'), ('G21', 'clean-session-consumption'),
        )
        gates = tuple(gate for gate, _ in steps)
        for index, (gate, action) in enumerate(steps):
            with self.subTest(missing=gate):
                waiting = p.qualify_sequence(gates[:index])
                self.assertEqual((waiting.next_gate, waiting.next_action), (gate, action))
                self.assertFalse(waiting.handoff_ready)
        for reported in (gates[:13] + gates[14:], gates[:13] + ('G12',), ('G08',), gates + ('G22',)):
            with self.subTest(reported=reported):
                self.assertIsNotNone(p.qualify_sequence(reported).unexpected_gate)
                self.assertFalse(p.qualify_sequence(reported).handoff_ready)
        handoff = p.qualify_sequence(gates)
        self.assertTrue(handoff.handoff_ready)
        self.assertIsNone(handoff.next_gate)
        self.assertFalse(handoff.authorized)


class IdentityTest(unittest.TestCase):
    def managed(self) -> tuple[p.ManagedDiscovery, p.ManagedHandoff]:
        change = '/work/project/openspec/changes/limit'
        paths = tuple(f'{change}/{name}' for name in (
            'brainstorm.md', 'proposal.md', 'design.md', 'specs/payment/spec.md', 'tasks.md', 'plan.md',
        ))
        binding = p.ManagedBinding(
            root='/work/project', change_id='limit', change_path=change, schema='superpowers-bridge',
            schema_origin='user', bundle_path='/ref/bundle', bundle_version='2.2.0', schema_version='2',
            bundle_pin='a' * 40, owner='planning-maintainer', output_paths=paths, task_index=paths[4],
        )
        before = p.ManagedDiscovery(
            binding, editable_indexes=(paths[4],), observation_id='discovery-1', reference=p.BundleReference(
                path='/ref/bundle', version='2.2.0', schema_version='2', pin='a' * 40,
            ),
        )
        native = p.NativeStatus(
            apply_requires=('plan',),
            artifacts=(
                ('brainstorm', 'done'), ('proposal', 'done'), ('design', 'done'),
                ('specs', 'done'), ('tasks', 'done'), ('plan', 'done'),
                ('verify', 'ready'), ('retrospective', 'blocked'),
            ),
            is_planning_complete=False, root='/work/project', change_path=change, schema='superpowers-bridge',
        )
        plan = p.PlanIdentity('b' * 64, 'c' * 64, 'limit', ('BR-LIMIT',), ('2.1',))
        bridge = p.ValidationObservation(
            binding, plan.input_sha256, passed=True, validator='bridge-planning',
            marked=True, require_skills=True, require_coverage=True,
        )
        strict = p.ValidationObservation(
            binding, plan.input_sha256, passed=True, validator='openspec-validate', strict=True,
        )
        handoff = p.ManagedHandoff(
            replace(before, observation_id='discovery-2'), ('limit',), native, plan, strict, bridge, plan,
        )
        return before, handoff

    def test_ac_identity_managed(self) -> None:
        before, handoff = self.managed()
        assert handoff.strict is not None and handoff.bridge is not None and handoff.native is not None
        self.assertEqual(p.qualify_managed_authoring(before).status, 'authoring')
        result = p.qualify_managed_handoff(before, handoff)
        self.assertEqual((result.mode, result.status, result.issues), ('openspec-managed', 'managed-handoff', ()))
        self.assertFalse(result.authorized)
        variants = (
            (replace(handoff, listed_change_ids=('different',)), 'native_listing'),
            (replace(handoff, native=replace(handoff.native, change_path='/work/other/limit')), 'native_status.change_path'),
            (replace(handoff, strict=None), 'strict_validation'),
            (replace(handoff, bridge=None), 'bridge_planning'),
            (replace(handoff, strict=replace(handoff.strict, passed=False)), 'strict_validation'),
            (replace(handoff, strict=replace(handoff.strict, input_sha256='d' * 64)), 'strict_validation.input_sha256'),
            (replace(handoff, bridge=replace(handoff.bridge, marked=False)), 'bridge_planning.marked'),
            (replace(handoff, bridge=replace(handoff.bridge, require_coverage=False)), 'bridge_planning.require_coverage'),
            (replace(handoff, bridge=replace(handoff.bridge, require_skills=False)), 'bridge_planning.require_skills'),
            (replace(handoff, fresh_read=None), 'fresh_read'),
            (replace(handoff, fresh_read=replace(handoff.plan, change_id='elsewhere')), 'fresh_read'),
            (replace(handoff, fresh_read=replace(handoff.plan, rules=('BR-OTHER',))), 'fresh_read'),
            (replace(handoff, fresh_read=replace(handoff.plan, holds=())), 'fresh_read'),
        )
        for observation, diagnostic in variants:
            with self.subTest(diagnostic=diagnostic):
                stopped = p.qualify_managed_handoff(before, observation)
                self.assertEqual(stopped.status, 'blocked')
                self.assertIn(diagnostic, stopped.issues)

    def test_ac_identity_stage(self) -> None:
        _, handoff = self.managed()
        status = handoff.native
        self.assertIsNotNone(status)
        assert status is not None
        stage = p.check_artifact_stage(status)
        self.assertTrue(stage.ready)
        self.assertIs(stage.native, status)
        self.assertIs(stage.native.is_planning_complete, False)
        self.assertEqual(dict(stage.native.artifacts)['verify'], 'ready')
        self.assertEqual(dict(stage.native.artifacts)['retrospective'], 'blocked')
        for missing in ('brainstorm', 'proposal', 'design', 'specs', 'tasks', 'plan'):
            with self.subTest(missing=missing):
                observations = tuple(item for item in status.artifacts if item[0] != missing)
                for shortened in (observations, observations + ((missing, 'ready'),)):
                    incomplete = p.check_artifact_stage(replace(status, artifacts=shortened))
                    self.assertFalse(incomplete.ready)
                    self.assertIn(f'artifacts.{missing}', incomplete.issues)
        self.assertFalse(p.check_artifact_stage(replace(status, apply_requires=('verify',))).ready)
        self.assertFalse(p.check_artifact_stage(replace(status, artifacts=status.artifacts + (('plan', 'done'),))).ready)

    def test_ac_identity_mismatch(self) -> None:
        before, handoff = self.managed()
        unreviewed = replace(before, binding=replace(before.binding, bundle_pin='f' * 40))
        self.assertIn('reference.bundle_pin', p.qualify_managed_authoring(unreviewed).issues)
        self.assertIn('reference', p.qualify_managed_authoring(replace(before, reference=None)).issues)
        for name in (
            'root', 'change_id', 'change_path', 'schema', 'schema_origin', 'bundle_path',
            'bundle_version', 'schema_version', 'bundle_pin', 'owner', 'output_paths', 'task_index',
        ):
            with self.subTest(missing=name):
                missing = replace(before.binding, **{name: () if name == 'output_paths' else ''})
                result = p.qualify_managed_authoring(replace(before, binding=missing))
                self.assertEqual((result.mode, result.status), ('openspec-managed', 'blocked'))
                self.assertIn(name, result.issues)
        for indexes in ((), (before.binding.task_index, '/work/alternate.md'), (before.binding.task_index,) * 2):
            with self.subTest(indexes=indexes):
                competing = replace(before, editable_indexes=indexes)
                self.assertIn('editable_indexes', p.qualify_managed_authoring(competing).issues)
                rediscovered = replace(handoff.discovery, editable_indexes=indexes)
                self.assertIn(
                    'editable_indexes',
                    p.qualify_managed_handoff(before, replace(handoff, discovery=rediscovered)).issues,
                )
        for field, value in (
            ('change_path', '/work/project/openspec/changes/other'),
            ('schema_origin', 'project'),
            ('bundle_path', '/work/candidate-bundle'),
            ('bundle_pin', 'f' * 40),
        ):
            with self.subTest(swapped=field):
                rediscovered = replace(handoff.discovery, binding=replace(handoff.discovery.binding, **{field: value}))
                result = p.qualify_managed_handoff(before, replace(handoff, discovery=rediscovered))
                self.assertEqual((result.mode, result.status), ('openspec-managed', 'blocked'))
                self.assertIn(field, result.issues)
                self.assertNotIn('rediscovery', result.issues)
        assert handoff.bridge is not None
        swapped = replace(handoff.bridge, binding=replace(before.binding, bundle_path='/work/candidate-bundle'))
        result = p.qualify_managed_handoff(before, replace(handoff, bridge=swapped))
        self.assertEqual(result.status, 'blocked')
        self.assertIn('bridge_planning.bundle_path', result.issues)

    def test_managed_authoring_binds_each_reference_output_role(self) -> None:
        before, handoff = self.managed()
        change = before.binding.change_path
        paths = before.binding.output_paths
        for role, file in (
            ('brainstorm', 'brainstorm.md'), ('proposal', 'proposal.md'), ('design', 'design.md'),
            ('specs', 'specs/payment/spec.md'), ('tasks', 'tasks.md'), ('plan', 'plan.md'),
        ):
            with self.subTest(role=role):
                missing = tuple(path for path in paths if path != f'{change}/{file}')
                authoring = replace(before, binding=replace(before.binding, output_paths=missing))
                result = p.qualify_managed_authoring(authoring)
                self.assertEqual(result.status, 'blocked')
                self.assertIn(f'output_paths.{role}', result.issues)
        for wrong_role, relative in (
            ('plan', 'notes/plan.md'),
            ('specs', 'specs/spec.md'),
            ('specs', 'specs/payment/archive/spec.md'),
            ('specs', 'specs/payment/notes.md'),
        ):
            with self.subTest(relative=relative):
                replaced = 'plan.md' if wrong_role == 'plan' else 'specs/payment/spec.md'
                wrong = tuple(f'{change}/{relative}' if path == f'{change}/{replaced}' else path for path in paths)
                authoring = replace(before, binding=replace(before.binding, output_paths=wrong))
                self.assertIn(f'output_paths.{wrong_role}', p.qualify_managed_authoring(authoring).issues)
        bare = replace(before, binding=replace(before.binding, output_paths=(before.binding.task_index,)))
        self.assertEqual(p.qualify_managed_authoring(bare).status, 'blocked')
        extra = paths + (f'{change}/specs/credits/spec.md', f'{change}/verify.md', f'{change}/candidate-manifest.json')
        extended = replace(before, binding=replace(before.binding, output_paths=extra))
        self.assertEqual(p.qualify_managed_authoring(extended).status, 'authoring')
        rediscovered = replace(handoff.discovery, binding=replace(handoff.discovery.binding, output_paths=extra))
        result = p.qualify_managed_handoff(before, replace(handoff, discovery=rediscovered))
        self.assertIn('output_paths', result.issues)
        self.assertNotIn('rediscovery', result.issues)

    def test_managed_progress_index_must_be_the_reference_tasks_artifact(self) -> None:
        before, _ = self.managed()
        wrong_index = f'{before.binding.change_path}/plan.md'
        reassigned = replace(
            before, binding=replace(before.binding, task_index=wrong_index), editable_indexes=(wrong_index,),
        )
        result = p.qualify_managed_authoring(reassigned)
        self.assertEqual(result.status, 'blocked')
        self.assertIn('task_index', result.issues)

    def test_managed_handoff_rejects_replayed_authoring_discovery(self) -> None:
        before, handoff = self.managed()
        replay = p.qualify_managed_handoff(before, replace(handoff, discovery=replace(before)))
        self.assertEqual(replay.status, 'blocked')
        self.assertIn('rediscovery', replay.issues)

    def test_managed_handoff_rejects_reused_and_swapped_validators(self) -> None:
        before, handoff = self.managed()
        assert handoff.strict is not None and handoff.bridge is not None
        bridge = handoff.bridge
        strict = replace(handoff.strict, marked=True, require_skills=True, require_coverage=True)
        for case, wrong, diagnostic in (
            ('reuse bridge', replace(handoff, strict=replace(bridge, strict=True)), 'strict_validation.validator'),
            ('reuse strict', replace(handoff, bridge=replace(strict)), 'bridge_planning.validator'),
            ('swap validators', replace(handoff, strict=bridge, bridge=strict), 'strict_validation.validator'),
            ('non-strict native', replace(handoff, strict=replace(handoff.strict, strict=False)), 'strict_validation.strict'),
        ):
            with self.subTest(case=case):
                result = p.qualify_managed_handoff(before, wrong)
                self.assertEqual(result.status, 'blocked')
                self.assertIn(diagnostic, result.issues)

    def test_ac_identity_standalone(self) -> None:
        source = p.StandaloneDiscovery(
            source='/docs/training.md', owner='docs-owner', editable_sources=('/docs/training.md',),
            explicit=True, permitted=True, observation_id='source-read-1',
        )
        self.assertEqual(p.qualify_standalone(source).status, 'authoring')
        fresh = replace(source, observation_id='source-read-2')
        result = p.qualify_standalone(fresh, before=source, structure_passed=True)
        self.assertEqual((result.mode, result.status), ('standalone', 'structure-only'))
        self.assertFalse(result.authorized)
        for variant, field in (
            (replace(fresh, explicit=False), 'explicit'),
            (replace(fresh, permitted=False), 'permitted'),
            (replace(fresh, project_change=True), 'project_change'),
            (replace(fresh, openspec_root='/work/project'), 'openspec_root'),
            (replace(fresh, editable_sources=(source.source, '/docs/copy.md')), 'editable_sources'),
            (replace(fresh, owner='other-owner'), 'owner'),
            (replace(fresh, source='/docs/other.md', editable_sources=('/docs/other.md',)), 'source'),
        ):
            with self.subTest(field=field):
                blocked = p.qualify_standalone(variant, before=source, structure_passed=True)
                self.assertEqual(blocked.status, 'blocked')
                self.assertIn(field, blocked.issues)
        self.assertIn('structure', p.qualify_standalone(fresh, before=source).issues)

    def test_standalone_handoff_rejects_replayed_authoring_discovery(self) -> None:
        source = p.StandaloneDiscovery('/docs/training.md', 'owner', ('/docs/training.md',), True, True, 'read-1')
        replay = p.qualify_standalone(replace(source), before=source, structure_passed=True)
        self.assertEqual(replay.status, 'blocked')
        self.assertIn('rediscovery', replay.issues)

    def import_fixtures(self) -> tuple[p.ImportRequest, p.ImportEvidence]:
        before, handoff = self.managed()
        tasks: tuple[TaskProgress, ...] = (('1.2', 'done'), ('2.1', 'open'), ('2.2', 'in-progress'))
        request = p.ImportRequest(
            source='/legacy/work.md', owner='legacy-owner', source_sha256='e' * 64,
            transfer_permitted=True, destination=before, source_progress=tasks,
            destination_progress=tasks, previous_snapshot='d' * 64,
        )
        evidence = p.ImportEvidence(
            handoff, source_sha256=request.source_sha256, destination_progress=tasks,
            links_reconciled=True, holds_for_snapshot=handoff.plan.snapshot,
            source_after=p.ImportSourceObservation(
                source=request.source, owner=request.owner, source_sha256=request.source_sha256,
                destination=handoff.discovery.binding, observation_id=handoff.discovery.observation_id, editable=False,
            ),
        )
        return request, evidence

    def test_ac_identity_pending(self) -> None:
        import_request, evidence = self.import_fixtures()
        for case, condition in (
            (replace(import_request, transfer_permitted=False), 'transfer_permission'),
            (replace(import_request, destination=None), 'destination'),
            (replace(import_request, source_sha256=''), 'source_sha256'),
            (replace(import_request, destination_progress=None), 'destination_progress'),
            (replace(import_request, destination_progress=(('1.2', 'open'), ('2.1', 'open'))), 'destination_progress'),
        ):
            with self.subTest(condition=condition):
                pending = p.qualify_import(case)
                self.assertEqual((pending.mode, pending.status), ('import', 'pending'))
                self.assertIn(condition, pending.issues)
                self.assertFalse(pending.transfer_ready)
                self.assertFalse(pending.authorized)
        prepared = p.qualify_import(import_request)
        self.assertEqual((prepared.mode, prepared.status), ('import', 'pending'))
        self.assertTrue(prepared.transfer_ready)
        self.assertFalse(prepared.authorized)
        assert import_request.destination is not None
        competitor = replace(
            evidence.handoff.discovery,
            editable_indexes=(import_request.destination.binding.task_index, import_request.source),
        )
        swapped = replace(evidence, handoff=replace(evidence.handoff, discovery=competitor))
        for candidate, condition in (
            (swapped, 'editable_indexes'),
            (replace(evidence, handoff=replace(evidence.handoff, discovery=import_request.destination)), 'rediscovery'),
            (replace(evidence, handoff=replace(evidence.handoff, strict=None)), 'strict_validation'),
            (replace(evidence, handoff=replace(evidence.handoff, bridge=None)), 'bridge_planning'),
            (replace(evidence, links_reconciled=False), 'links'),
            (replace(evidence, destination_progress=(('1.2', 'open'),)), 'destination_progress'),
            (replace(evidence, holds_for_snapshot=import_request.previous_snapshot), 'holds_for_snapshot'),
            (replace(evidence, source_sha256='8' * 64), 'source_sha256'),
        ):
            with self.subTest(condition=condition):
                pending = p.qualify_import(import_request, candidate)
                self.assertEqual((pending.mode, pending.status), ('import', 'pending'))
                self.assertIn(condition, pending.issues)
                self.assertFalse(pending.transfer_ready)

    def test_ac_identity_imported(self) -> None:
        import_request, evidence = self.import_fixtures()
        result = p.qualify_import(import_request, evidence)
        self.assertEqual((result.mode, result.status, result.issues), ('openspec-managed', 'managed-handoff', ()))
        self.assertFalse(result.authorized)
        self.assertFalse(result.transfer_ready)
        stale = p.qualify_import(replace(import_request, previous_snapshot=evidence.handoff.plan.snapshot), evidence)
        self.assertEqual((stale.mode, stale.status), ('import', 'pending'))
        self.assertIn('snapshot', stale.issues)

    def test_import_requires_post_transfer_editability_of_the_frozen_source(self) -> None:
        request, evidence = self.import_fixtures()
        self.assertEqual(request.source, '/legacy/work.md')
        self.assertNotIn(request.source, evidence.handoff.discovery.editable_indexes)
        pending = p.qualify_import(request, replace(evidence, source_after=None))
        self.assertEqual((pending.mode, pending.status), ('import', 'pending'))
        self.assertIn('source_after', pending.issues)

    def test_import_source_readback_binds_source_owner_and_fresh_destination(self) -> None:
        request, evidence = self.import_fixtures()
        source_after = evidence.source_after
        assert source_after is not None
        for issue, readback in (
            ('source', replace(source_after, source='/legacy/other.md')),
            ('owner', replace(source_after, owner='other-owner')),
            ('source_sha256', replace(source_after, source_sha256='6' * 64)),
            ('destination', replace(source_after, destination=replace(source_after.destination, change_id='other'))),
            ('observation_id', replace(source_after, observation_id='discovery-1')),
            ('editable', replace(source_after, editable=True)),
        ):
            with self.subTest(issue=issue):
                pending = p.qualify_import(request, replace(evidence, source_after=readback))
                self.assertEqual((pending.mode, pending.status), ('import', 'pending'))
                self.assertFalse(pending.transfer_ready)
                self.assertIn(f'source_after.{issue}', pending.issues)

    def test_import_checks_reference_output_roles_before_transfer(self) -> None:
        request, _ = self.import_fixtures()
        destination = request.destination
        assert destination is not None
        incomplete = replace(destination, binding=replace(
            destination.binding, output_paths=(destination.binding.task_index,),
        ))
        pending = p.qualify_import(replace(request, destination=incomplete))
        self.assertEqual(pending.status, 'pending')
        self.assertFalse(pending.transfer_ready)
        self.assertIn('output_paths.plan', pending.issues)

    def test_import_cannot_reuse_bridge_validation_as_strict_validation(self) -> None:
        request, evidence = self.import_fixtures()
        assert evidence.handoff.bridge is not None
        reused = replace(evidence, handoff=replace(evidence.handoff, strict=replace(evidence.handoff.bridge)))
        result = p.qualify_import(request, reused)
        self.assertEqual((result.mode, result.status), ('import', 'pending'))
        self.assertIn('strict_validation.validator', result.issues)
