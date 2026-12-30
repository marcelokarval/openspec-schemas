"""Offline BR-MATRIX contrasts for the portable qualification boundary."""

from __future__ import annotations

from dataclasses import replace
import importlib.util
import json
from pathlib import Path
from typing import TYPE_CHECKING, cast
import unittest

from bridge.config import resolve_config

if TYPE_CHECKING:
    from bridge import qualification as q


ROOT = Path(__file__).resolve().parents[1]


class ConformanceTest(unittest.TestCase):
    def qualifier(self):
        # A new component has no importable baseline. Fail on the missing
        # capability inside each policy test, not while discovering the suite.
        if importlib.util.find_spec("bridge.qualification") is None:
            self.fail("No portable qualification result for the tested operation")
        from bridge import qualification
        return qualification

    def composition(self) -> q.Composition:
        port = self.qualifier()
        return port.Composition(
            harness="example-host", version="2.1", backend_sha256="a" * 64,
            binary_sha256="b" * 64, plugin_sha256s=("c" * 64, "d" * 64),
            adapter_revision="e" * 40, operation="edit", capability="direct",
            policy_sha256="f" * 64, root="root-1", target="local-1",
        )

    def observation(self, row: q.Composition) -> q.Observation:
        port = self.qualifier()
        first, second, third = (
            port.CallBinding("session-1", "root-1", "local-1", "call-" + call, "1" * 64)
            for call in ("positive", "negative", "native")
        )
        positive = port.Trial(
            row, first, first, first, authorized=True, gate="abstain", native="accepted",
            executor_entered=True, effect_count=1, effect_verified=True,
        )
        negative = port.Trial(
            row, second, second, second, authorized=True, gate="refuse", native="not-reached",
            executor_entered=False, effect_count=0, effect_verified=True, pre_effect_veto=True,
        )
        native = port.Trial(
            row, third, third, third, authorized=True, gate="abstain", native="refused",
            executor_entered=False, effect_count=0, effect_verified=True,
        )
        return port.Observation(
            "live", row, row, event=positive, positive=positive, negative=negative,
            native_refusal=native,
        )

    def test_ac_matrix_split_keeps_veto_delivery_and_fixture_distinct(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        delegation = replace(edit, operation="delegate")
        live_edit = self.observation(edit)
        context = port.CallBinding("session-2", "root-1", "local-1", "call-context", "9" * 64)
        delivery = port.Observation("live", delegation, delegation, delivery=port.Delivery(delegation, context))
        edit_result = port.qualify(edit, observed=live_edit)
        delivery_result = port.qualify(delegation, contract_level=2, observed=delivery)
        fixture_result = port.qualify(edit, contract_level=2, observed=replace(live_edit, environment="fixture"))
        self.assertEqual(
            tuple((item.contract_level, item.live_level, item.reason) for item in (
                edit_result, delivery_result, fixture_result,
            )),
            ((None, 4, "veto-proven"), (2, 2, "delivery-only"), (2, None, "fixture-only")),
        )
        self.assertTrue(all(item.execution_authorized is False for item in (
            edit_result, delivery_result, fixture_result,
        )))

    def test_ac_matrix_stale_invalidates_only_affected_row(self) -> None:
        port = self.qualifier()
        original = self.composition()
        prior = self.observation(original)
        unrelated = replace(original, operation="move", policy_sha256="0" * 64)
        other = self.observation(unrelated)
        changes = (
            replace(original, plugin_sha256s=("d" * 64, "c" * 64)),
            replace(original, binary_sha256="1" * 64),
            replace(original, backend_sha256="2" * 64),
            replace(original, adapter_revision="3" * 40),
            replace(original, policy_sha256="4" * 64),
            replace(original, capability="nested"),
            replace(original, version="2.2"),
        )
        self.assertEqual(port.qualify(original, observed=prior).live_level, 4)
        for changed in changes:
            with self.subTest(changed=changed):
                stale = port.qualify(changed, observed=prior)
                self.assertEqual((stale.live_level, stale.reason), (None, "composition-drift"))
                fresh = self.observation(changed)
                self.assertEqual(port.qualify(changed, observed=replace(fresh, positive=None)).live_level, 3)
                self.assertEqual(port.qualify(changed, observed=replace(fresh, negative=None)).live_level, 3)
                self.assertEqual(port.qualify(changed, observed=fresh).live_level, 4)
                self.assertEqual(port.qualify(unrelated, observed=other).live_level, 4)
        self.assertEqual(
            port.qualify(original, observed=replace(prior, after=changes[0])).reason,
            "composition-drift",
        )

    def test_absent_live_evidence_never_inherits_local_validation(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        no_evidence = port.qualify(edit)
        self.assertEqual((no_evidence.contract_level, no_evidence.live_level), (None, None))
        for level in (0, 1, 2):
            with self.subTest(level=level):
                result = port.qualify(edit, contract_level=level)
                self.assertEqual((result.contract_level, result.live_level), (level, None))
        unknown = replace(edit, plugin_sha256s=None)
        self.assertEqual(
            port.qualify(unknown, observed=self.observation(unknown)).reason, "incomplete-composition",
        )

    def test_controls_cannot_borrow_another_root_or_target(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive, negative = observed.positive, observed.negative
        assert positive is not None and negative is not None
        self.assertEqual(port.qualify(edit, observed=observed).live_level, 4)
        remote = replace(negative.checked, target="remote")
        outside = replace(negative.checked, root="other-root")
        for operand in (remote, outside):
            with self.subTest(operand=operand):
                wrong_control = replace(negative, checked=operand, final=operand, result=operand)
                self.assertEqual(port.qualify(edit, observed=replace(observed, negative=wrong_control)).live_level, 3)
        self.assertTrue(hasattr(edit, "root"), "Live qualification does not bind a current root")
        changed = replace(edit, root="other-root")
        stale = port.qualify(changed, observed=observed)
        self.assertEqual((stale.live_level, stale.reason), (None, "composition-drift"))

    def test_delivery_requires_a_bound_observation(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        self.assertTrue(hasattr(port, "Delivery"), "Unbound delivery flags can claim L2")
        actual = port.CallBinding("session-2", "root-1", "local-1", "call-context", "9" * 64)
        for operand in (replace(actual, root="other-root"), replace(actual, target="remote"),
                        replace(actual, session="")):
            with self.subTest(operand=operand):
                wrong_delivery = port.Observation("live", edit, edit, delivery=port.Delivery(edit, operand))
                self.assertIsNone(port.qualify(edit, observed=wrong_delivery).live_level)
        unrelated = replace(edit, operation="delegate")
        wrong_operation = port.Observation(
            "live", edit, edit, delivery=port.Delivery(unrelated, actual),
        )
        self.assertIsNone(port.qualify(edit, observed=wrong_operation).live_level)

    def test_zero_effect_does_not_establish_veto_or_preserve_native_refusal(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive, negative, native = observed.positive, observed.negative, observed.native_refusal
        assert positive is not None and negative is not None and native is not None
        weakened = (
            replace(observed, negative=replace(negative, gate="abstain")),
            replace(observed, negative=replace(negative, pre_effect_veto=False)),
            replace(observed, negative=replace(negative, executor_entered=True)),
            replace(observed, negative=replace(negative, effect_count=1)),
            replace(observed, negative=replace(negative, effect_count=False)),
            replace(observed, negative=replace(negative, effect_verified=False)),
            replace(observed, negative=replace(negative, authorized=False)),
            replace(observed, positive=replace(positive, effect_count=0)),
            replace(observed, native_refusal=replace(native, native="not-reached")),
            replace(observed, native_refusal=replace(native, gate="refuse")),
            replace(observed, native_refusal=replace(native, checked=positive.checked,
                                                    final=positive.final, result=positive.result)),
            replace(observed, negative=replace(negative, composition=replace(edit, capability="delegated"))),
        )
        for index, evidence in enumerate(weakened):
            with self.subTest(index=index):
                result = port.qualify(edit, observed=evidence)
                self.assertEqual((result.live_level, result.reason), (3, "controls-unproven"))
        self.assertEqual(port.qualify(edit, observed=observed).live_level, 4)

    def test_event_must_correlate_final_operand_and_result(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        event = observed.event
        assert event is not None and event.final is not None
        for final in (
            replace(event.final, session="another-session"),
            replace(event.final, root="other-root"),
            replace(event.final, target="remote-backend"),
            replace(event.final, call="different-call"),
        ):
            with self.subTest(final=final):
                bad = replace(observed, event=replace(event, final=final, result=final))
                self.assertIsNone(port.qualify(edit, observed=bad).live_level)
        final = replace(event.final, request_sha256="2" * 64)
        drifted = replace(observed, event=replace(event, final=final, result=final))
        result = port.qualify(edit, observed=drifted)
        self.assertEqual((result.live_level, result.reason), (3, "argument-drift"))
        no_result = replace(drifted, event=replace(event, final=final, result=None))
        self.assertIsNone(port.qualify(edit, observed=no_result).live_level)

    def test_l5_requires_a_separate_authorized_end_to_end_control(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive = observed.positive
        assert positive is not None
        call = replace(positive.checked, call="call-end-to-end")
        end = replace(positive, checked=call, final=call, result=call, end_to_end_verified=True)
        for evidence in (positive, replace(end, authorized=False), replace(end, end_to_end_verified=False),
                         replace(end, composition=replace(edit, operation="move"))):
            with self.subTest(evidence=evidence):
                self.assertEqual(port.qualify(edit, observed=replace(observed, end_to_end=evidence)).live_level, 4)
        result = port.qualify(edit, observed=replace(observed, end_to_end=end))
        self.assertEqual((result.live_level, result.reason, result.execution_authorized),
                         (5, "end-to-end-proven", False))

    def test_correlated_argument_drift_caps_every_trial_role_at_l3(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive = observed.positive
        assert positive is not None
        checked = replace(positive.checked, call="call-journey")
        end = replace(positive, checked=checked, final=checked, result=checked)
        for role, trial in (
            ("event", observed.event), ("positive", positive), ("negative", observed.negative),
            ("native_refusal", observed.native_refusal), ("end_to_end", end),
            ("end_to_end", replace(end, end_to_end_verified=True)),
        ):
            assert trial is not None
            final = replace(trial.checked, request_sha256="2" * 64)
            with self.subTest(role=role, readback=trial.end_to_end_verified):
                drifted = replace(trial, final=final, result=final)
                result = port.qualify(edit, observed=replace(observed, **{role: drifted}))
                self.assertEqual((result.live_level, result.reason), (3, "argument-drift"))

    def test_executor_entry_or_effect_despite_refusal_caps_at_l3(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        negative, native = observed.negative, observed.native_refusal
        assert negative is not None and native is not None
        for trial in (negative, native):
            distinct = replace(trial.checked, call="call-refusal-violation")
            for call in (trial.checked, distinct):
                refused = replace(trial, checked=call, final=call, result=call, effect_verified=False)
                for violation in (replace(refused, executor_entered=True), replace(refused, effect_count=1)):
                    for role in ("event", "end_to_end"):
                        with self.subTest(role=role, native=trial.native, call=call.call,
                                          entered=violation.executor_entered, effects=violation.effect_count):
                            outcome = port.qualify(edit, observed=replace(observed, **{role: violation}))
                            self.assertEqual(outcome.live_level, 3)

    def test_same_call_with_incompatible_request_digests_caps_at_l3(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive = observed.positive
        assert positive is not None
        checked = replace(positive.checked, call="call-journey")
        end = replace(positive, checked=checked, final=checked, result=checked, end_to_end_verified=True)
        for trial in (positive, end):
            other = replace(trial.checked, request_sha256="2" * 64)
            event = replace(trial, checked=other, final=other, result=other)
            with self.subTest(call=trial.checked.call):
                result = port.qualify(edit, observed=replace(observed, event=event, end_to_end=end))
                self.assertEqual((result.live_level, result.reason), (3, "argument-drift"))

    def test_same_call_refusal_contradicts_positive_or_only_end_to_end(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive = observed.positive
        assert positive is not None
        checked = replace(positive.checked, call="call-journey")
        end = replace(positive, checked=checked, final=checked, result=checked, end_to_end_verified=True)
        for trial, ceiling in ((positive, 3), (end, 4)):
            with self.subTest(ceiling=ceiling):
                event = replace(trial, native="refused", executor_entered=False, effect_count=0)
                result = port.qualify(edit, observed=replace(observed, event=event, end_to_end=end))
                self.assertEqual((result.live_level, result.execution_authorized), (ceiling, False))

    def test_compatible_same_call_facts_can_prove_a_refusal_violation(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        binding = port.CallBinding("session-1", "root-1", "local-1", "call-extra", "3" * 64)
        partial = port.Trial(edit, binding, binding, binding)
        refused = replace(partial, gate="refuse")
        effects = replace(partial, effect_count=1)
        for event, end in ((refused, effects), (effects, refused)):
            with self.subTest(event=event):
                result = port.qualify(edit, observed=replace(observed, event=event, end_to_end=end))
                self.assertEqual(result.live_level, 3)

    def test_same_call_compares_explicit_dispositions_and_effects_by_type(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive = observed.positive
        assert positive is not None
        binding = positive.checked
        partial = port.Trial(edit, binding, binding, binding)
        for field, event in (
            ("gate", replace(partial, gate="refuse")),
            ("native", replace(partial, native="not-reached")),
            ("executor_entered", replace(partial, executor_entered=False)),
            ("executor_type", replace(partial, executor_entered=cast(bool, 1))),
            ("effect_count", replace(partial, effect_count=0)),
            ("effect_type", replace(partial, effect_count=True)),
        ):
            with self.subTest(field=field):
                self.assertEqual(port.qualify(edit, observed=replace(observed, event=event)).live_level, 3)
        negative = observed.negative
        assert negative is not None
        with self.subTest(field="pre_effect_veto"):
            event = replace(negative, pre_effect_veto=False)
            self.assertEqual(port.qualify(edit, observed=replace(observed, event=event)).live_level, 3)

    def test_missing_facts_or_unrelated_calls_do_not_contradict_proof(self) -> None:
        port = self.qualifier()
        edit = self.composition()
        observed = self.observation(edit)
        positive, negative = observed.positive, observed.negative
        assert positive is not None and negative is not None
        checked = replace(positive.checked, call="call-journey")
        end = replace(positive, checked=checked, final=checked, result=checked, end_to_end_verified=True)
        incomplete = replace(end, result=None)
        unrelated = replace(negative, composition=replace(edit, operation="move"),
                            checked=checked, final=checked, result=checked, effect_count=1)
        malformed = replace(incomplete, result=checked, gate="refuse", executor_entered=None, effect_count=True)
        for trial in (None, incomplete, unrelated, malformed):
            with self.subTest(trial=trial):
                result = port.qualify(edit, observed=replace(observed, end_to_end=trial))
                self.assertEqual((result.live_level, result.execution_authorized), (4, False))

        # These are different observers of the same call. Role labels and the
        # lack of an oracle or disposition in one record do not dispute facts.
        binding = negative.checked
        sparse_event = port.Trial(edit, binding, binding, binding)
        readback_event = replace(end, end_to_end_verified=False, effect_verified=False, authorized=False)
        other_session = replace(checked, session="session-2")
        native_event = replace(negative, checked=other_session, final=other_session, result=other_session)
        for event in (sparse_event, readback_event, native_event):
            with self.subTest(event=event):
                result = port.qualify(edit, observed=replace(observed, event=event, end_to_end=end))
                self.assertEqual((result.live_level, result.execution_authorized), (5, False))

    def test_effective_policy_digest_binds_all_named_split_inputs(self) -> None:
        port = self.qualifier()
        base = resolve_config(project="version: 1\npolicy: {allowed_roles: [executor]}\n")
        narrower = resolve_config(project="version: 1\npolicy: {allowed_roles: [qa]}\n")
        fields = ("policy.allowed_roles", "policy.locked_fields")
        effective = {field: base.values[field] for field in fields}
        inputs = {"rules": "a" * 64, "scope": "b" * 64}
        required = frozenset(inputs)
        digest = port.policy_digest(effective, required_inputs=required, resolved_inputs=inputs)
        self.assertIsNotNone(digest)
        self.assertEqual(digest, port.policy_digest(
            dict(reversed(tuple(effective.items()))), required_inputs=required,
            resolved_inputs=dict(reversed(tuple(inputs.items()))),
        ))
        for part in inputs:
            with self.subTest(part=part):
                self.assertNotEqual(digest, port.policy_digest(
                    effective, required_inputs=required, resolved_inputs={**inputs, part: "c" * 64},
                ))
                self.assertIsNone(port.policy_digest(
                    effective, required_inputs=required, resolved_inputs={**inputs, part: "unresolved"},
                ))
        self.assertNotEqual(digest, port.policy_digest(
            {field: narrower.values[field] for field in fields}, required_inputs=required, resolved_inputs=inputs,
        ))
        self.assertIsNone(port.policy_digest(effective, required_inputs=required, resolved_inputs={"rules": "a" * 64}))
        self.assertIsNone(port.policy_digest(
            effective, required_inputs=required, resolved_inputs={**inputs, "unselected": "c" * 64},
        ))
        self.assertIsNone(port.policy_digest(None, required_inputs=required, resolved_inputs=inputs))

    def test_contract_separates_native_evidence_from_bridge_read_only_envelope(self) -> None:
        path = ROOT / "adapters" / "contract.json"
        self.assertTrue(path.is_file(), "No shared v1 adapter transport contract")
        schema = cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))
        alternatives = cast(list[dict[str, str]], schema["oneOf"])
        self.assertIn({"$ref": "../bridge/envelope.schema.json"}, alternatives)
        definitions = cast(dict[str, dict[str, object]], schema["$defs"])
        self.assertIs(definitions["nativeEvent"]["additionalProperties"], False)
        self.assertEqual(definitions["gateDecision"]["enum"], ["abstain", "refuse"])
        self.assertNotIn("execution_authorized", cast(dict[str, object], definitions["nativeEvent"]["properties"]))
        self.assertIn("composition", cast(list[str], definitions["gateResult"]["required"]))
