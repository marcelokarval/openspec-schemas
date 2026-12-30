"""Offline policy contrasts for the DSH direct native write boundary."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
import importlib.util
import json
from typing import TYPE_CHECKING, cast
import unittest

from bridge.qualification import CallBinding, Composition, Observation, Trial, qualify

if TYPE_CHECKING:
    from adapters.dsh import binding as dsh


ROOT = "/fixture/worktree"
PATH = ROOT + "/approved.txt"
SESSION = "native-session"
CALL = "toolu_write"


class DshBindingTest(unittest.TestCase):
    def adapter(self):
        if (importlib.util.find_spec("adapters.dsh") is None
                or importlib.util.find_spec("adapters.dsh.binding") is None):
            self.fail("The DSH write route has no portable root and target binding")
        from adapters.dsh import binding
        return binding

    def fixture(self) -> tuple[dsh.Assignment, dsh.WriteIntent]:
        adapter = self.adapter()
        row = Composition(
            "dsh", "0.2.2-rc.4", "a" * 64, "b" * 64, ("c" * 64,),
            "d" * 40, "write", "direct-local-fs", "e" * 64, "root-1", "local-1",
        )
        assignment = adapter.Assignment(
            row, "assignment-47", "portable-bridge", "scope-1", "snapshot-1",
            SESSION, ROOT, frozenset({PATH}),
        )
        return assignment, adapter.WriteIntent(
            row, SESSION, CALL, object(), ROOT, True, PATH, PATH, "f" * 64,
        )

    def gate(self, verdict: bool | None = True) -> Callable[[Composition, CallBinding], bool | None]:
        def decide(row: Composition, binding: CallBinding) -> bool | None:
            self.assertEqual((row.operation, row.capability), ("write", "direct-local-fs"))
            self.assertEqual((binding.session, binding.root, binding.target, binding.call),
                             (SESSION, "root-1", "local-1", CALL))
            return verdict
        return decide

    def unused_gate(self, _row: Composition, _binding: CallBinding) -> bool:
        self.fail("An ineligible route reached the gate")

    def test_ac_dsh_root_admitted_write_defers_to_the_native_host(self) -> None:
        assignment, intent = self.fixture()
        decision = self.adapter().check_write(assignment, intent, gate=self.gate())
        self.assertEqual((decision.disposition, decision.reason), ("defer", "no-objection"))
        event, gate = decision.checked_event, decision.gate_result
        assert event is not None and gate is not None
        self.assertEqual((event["version"], event["kind"], event["phase"]), (1, "native-event", "checked"))
        self.assertEqual((gate["version"], gate["kind"], gate["decision"], gate["reason"]),
                         (1, "gate-result", "abstain", "no-objection"))
        self.assertEqual(event["composition"], gate["composition"])
        self.assertEqual(event["binding"], gate["binding"])
        self.assertEqual(event["binding"], {
            "session": SESSION, "root": "root-1", "target": "local-1", "call": CALL,
            "request_sha256": event["binding"]["request_sha256"],
        })
        self.assertRegex(event["binding"]["request_sha256"], r"\A[0-9a-f]{64}\Z")
        serialized = json.dumps([event, gate])
        for private in (ROOT, PATH, "f" * 64, "assignment-47", "snapshot-1", "execution_authorized"):
            with self.subTest(private=private):
                self.assertNotIn(private, serialized)

    def test_ac_dsh_root_rejects_out_of_scope_destination_before_gate(self) -> None:
        assignment, intent = self.fixture()
        neighbor = ROOT + "-other/approved.txt"
        traversal = ROOT + "/../approved.txt"
        assignment = replace(assignment, write_paths=assignment.write_paths | {neighbor, traversal})
        for path in (neighbor, ROOT + "/other.txt", traversal):
            with self.subTest(path=path):
                changed = replace(intent, target_key=path, display_path=path)
                decision = self.adapter().check_write(assignment, changed, gate=self.unused_gate)
                self.assertEqual((decision.disposition, decision.reason), ("hold", "policy-blocked"))
                gate = decision.gate_result
                assert gate is not None
                self.assertEqual(gate["decision"], "refuse")

    def test_ac_dsh_root_missing_identity_does_not_invent_a_binding(self) -> None:
        assignment, intent = self.fixture()
        for changed in (
            replace(intent, session_id=None), replace(intent, call_id=""),
            replace(intent, token=None), replace(intent, effective_root=None),
            replace(intent, arguments_sha256=None), replace(intent, call_id="/not-an-id"),
        ):
            with self.subTest(changed=changed):
                decision = self.adapter().check_write(assignment, changed, gate=self.unused_gate)
                self.assertEqual((decision.disposition, decision.reason), ("hold", "identity-unbound"))
                self.assertIsNone(decision.checked_event)
                self.assertIsNone(decision.gate_result)

    def test_ac_dsh_root_unavailable_gate_holds_an_otherwise_bound_operation(self) -> None:
        assignment, intent = self.fixture()

        def broken(_row: Composition, _binding: CallBinding) -> bool:
            raise OSError("private gate failure")

        for gate in (None, self.gate(None), self.gate(cast(bool, 1)), broken):
            with self.subTest(gate=gate):
                decision = self.adapter().check_write(assignment, intent, gate=gate)
                self.assertEqual((decision.disposition, decision.reason), ("hold", "gate-unavailable"))
                reply = decision.gate_result
                assert reply is not None
                self.assertEqual((reply["decision"], reply["reason"]), ("refuse", "gate-unavailable"))
                self.assertNotIn("private", json.dumps(reply))

    def test_ac_dsh_root_unobserved_route_emits_no_native_tool_event(self) -> None:
        assignment, _ = self.fixture()
        decision = self.adapter().check_write(assignment, None, gate=self.unused_gate)
        self.assertEqual((decision.disposition, decision.reason), ("hold", "route-unqualified"))
        self.assertIsNone(decision.checked_event)
        self.assertIsNone(decision.gate_result)

    def test_ac_dsh_root_uses_effective_directory_after_ensure(self) -> None:
        assignment, intent = self.fixture()
        adapter = self.adapter()
        accepted = adapter.check_write(assignment, intent, gate=self.gate())
        self.assertEqual(accepted.disposition, "defer")
        restored = replace(intent, effective_root="/fixture/restored")
        denied = adapter.check_write(assignment, restored, gate=self.unused_gate)
        self.assertEqual((denied.disposition, denied.reason), ("hold", "binding-drift"))
        self.assertIsNone(denied.gate_result)

    def test_ac_dsh_root_target_only_drift_cannot_reuse_local_binding(self) -> None:
        assignment, intent = self.fixture()
        adapter = self.adapter()
        accepted = adapter.check_write(assignment, intent, gate=self.gate())
        event = accepted.checked_event
        assert event is not None
        local = CallBinding(SESSION, "root-1", "local-1", CALL, event["binding"]["request_sha256"])
        trial = Trial(intent.composition, local, None, local)
        old = Observation("fixture", intent.composition, intent.composition, event=trial)
        row = replace(intent.composition, target="local-2")
        drifted = replace(intent, composition=row)
        result = adapter.NativeResult(row, SESSION, CALL, intent.token)
        refused = adapter.check_write(assignment, drifted, gate=self.unused_gate)
        self.assertEqual((refused.disposition, refused.reason), ("hold", "binding-drift"))
        self.assertIsNone(refused.checked_event)
        self.assertIsNone(refused.gate_result)
        self.assertIsNone(accepted.result_event(result))
        self.assertIsNone(qualify(row, observed=old).live_level)

    def test_ac_dsh_root_remote_or_unknown_backend_has_no_local_fallback(self) -> None:
        assignment, intent = self.fixture()
        for known_local, target in ((False, "remote-1"), (None, "local-1")):
            with self.subTest(known_local=known_local):
                row = replace(intent.composition, target=target)
                changed = replace(intent, composition=row, local_fs=known_local)
                # Even matching assignment IDs cannot turn an unverified
                # filesystem into the supported local provider.
                decision = self.adapter().check_write(
                    replace(assignment, composition=row), changed, gate=self.unused_gate,
                )
                self.assertEqual((decision.disposition, decision.reason), ("hold", "route-unqualified"))
                self.assertIsNone(decision.gate_result)

    def test_result_correlates_by_execution_token_and_full_identity(self) -> None:
        assignment, intent = self.fixture()
        adapter = self.adapter()
        decision = adapter.check_write(assignment, intent, gate=self.gate())
        native = adapter.NativeResult(intent.composition, SESSION, CALL, intent.token)
        result = decision.result_event(native)
        checked = decision.checked_event
        assert result is not None and checked is not None
        self.assertEqual(result, {**checked, "phase": "result"})
        for changed in (
            replace(native, token=object()), replace(native, call_id="different"),
            replace(native, session_id="another"), replace(native, token=None),
            replace(native, composition=replace(intent.composition, root="root-2")),
        ):
            with self.subTest(changed=changed):
                self.assertIsNone(decision.result_event(changed))
        checked["binding"]["target"] = "substituted"
        self.assertEqual(decision.result_event(native), result)

    def test_effective_request_digest_changes_with_arguments_and_assignment_snapshot(self) -> None:
        assignment, intent = self.fixture()
        adapter = self.adapter()
        base = adapter.check_write(assignment, intent, gate=self.gate()).checked_event
        assert base is not None
        for bound, call in (
            (assignment, replace(intent, arguments_sha256="0" * 64)),
            (replace(assignment, snapshot="snapshot-2"), intent),
            (replace(assignment, change="alternate-change"), intent),
            (replace(assignment, scope="scope-2"), intent),
            (replace(assignment, assignment_id="assignment-48"), intent),
        ):
            with self.subTest(bound=bound, call=call):
                event = adapter.check_write(bound, call, gate=self.gate()).checked_event
                assert event is not None
                self.assertNotEqual(event["binding"]["request_sha256"], base["binding"]["request_sha256"])

    def test_alias_to_a_different_effective_operand_holds_before_gate(self) -> None:
        assignment, intent = self.fixture()
        changed = replace(intent, display_path=ROOT + "/linked.txt")
        decision = self.adapter().check_write(assignment, changed, gate=self.unused_gate)
        self.assertEqual((decision.disposition, decision.reason), ("hold", "binding-drift"))
        self.assertIsNone(decision.gate_result)

    def test_explicit_policy_refusal_is_not_gate_outage(self) -> None:
        assignment, intent = self.fixture()
        decision = self.adapter().check_write(assignment, intent, gate=self.gate(False))
        self.assertEqual((decision.disposition, decision.reason), ("hold", "policy-blocked"))
        reply = decision.gate_result
        assert reply is not None
        self.assertEqual(reply["decision"], "refuse")

    def test_different_native_operation_or_version_has_no_qualified_route(self) -> None:
        assignment, intent = self.fixture()
        for row in (
            replace(intent.composition, operation="edit"), replace(intent.composition, version="0.3.0-rc.1"),
            replace(intent.composition, capability="nested"),
        ):
            with self.subTest(row=row):
                decision = self.adapter().check_write(
                    replace(assignment, composition=row), replace(intent, composition=row), gate=self.unused_gate,
                )
                self.assertEqual((decision.disposition, decision.reason), ("hold", "route-unqualified"))
                self.assertIsNone(decision.checked_event)
