"""Offline BR-TRANSPORT / AC-AGY-CALLBACK contrasts; no AGY process."""

from __future__ import annotations

from dataclasses import replace
import importlib.util
import unittest

from bridge.projection import handle_project
from bridge.qualification import CallBinding, Composition
from test_packets import fixture_request

ROW = Composition(
    harness="agy", version="1.6.3", backend_sha256="a" * 64, binary_sha256="b" * 64,
    plugin_sha256s=("c" * 64,), adapter_revision="d" * 40, operation="edit_file",
    capability="local-pretool", policy_sha256="e" * 64, root="workspace-1", target="local-1",
)
CALL = CallBinding("conversation-1", "workspace-1", "local-1", "call-1", "1" * 64)
EXCLUDED = replace(CALL, call="call-2", request_sha256="2" * 64)
WIRE_ROW: dict[str, object] = {
    "harness": "agy", "version": "1.6.3", "backend_sha256": "a" * 64, "binary_sha256": "b" * 64,
    "plugin_sha256s": ["c" * 64], "adapter_revision": "d" * 40, "operation": "edit_file",
    "capability": "local-pretool", "policy_sha256": "e" * 64, "root": "workspace-1", "target": "local-1",
}


def wire(call: CallBinding) -> dict[str, object]:
    return {
        "version": 1, "composition": WIRE_ROW,
        "binding": {
            "session": call.session, "root": call.root, "target": call.target,
            "call": call.call, "request_sha256": call.request_sha256,
        },
    }


def event(call: CallBinding, phase: str = "checked") -> dict[str, object]:
    return dict(wire(call), kind="native-event", phase=phase)


def gate(call: CallBinding, decision: str, reason: str) -> dict[str, object]:
    return dict(wire(call), kind="gate-result", decision=decision, reason=reason)


class AgyAdapterTest(unittest.TestCase):
    def adapter(self):
        # Fail each behavior assertion on the missing port rather than failing
        # discovery by importing a module that doesn't exist in the baseline.
        if importlib.util.find_spec("adapters.agy") is None:
            self.fail("AGY contract behavior is unavailable")
        if importlib.util.find_spec("adapters.agy.binding") is None:
            self.fail("AGY contract behavior is unavailable")
        from adapters.agy import binding as port
        return port

    def test_permitted_local_operation_abstains_without_granting_native_permission(self) -> None:
        port = self.adapter()
        observed = port.check_write(
            ROW, CALL, checked=event(CALL), gate_result=gate(CALL, "abstain", "no-objection"),
        )
        self.assertEqual((observed.decision, observed.reason), ("abstain", "no-objection"))
        self.assertIs(observed.controlled_write_ready, False)
        self.assertIs(observed.execution_authorized, False)

    def test_excluded_local_operation_preserves_gate_refusal(self) -> None:
        port = self.adapter()
        observed = port.check_write(
            ROW, EXCLUDED, checked=event(EXCLUDED), gate_result=gate(EXCLUDED, "refuse", "policy-blocked"),
        )
        self.assertEqual((observed.decision, observed.reason), ("refuse", "policy-blocked"))

    def test_missing_identity_cannot_be_recovered_from_callback_or_gate(self) -> None:
        port = self.adapter()
        for identity in (None, replace(CALL, session=""), replace(CALL, root=""), replace(CALL, target=""),
                         replace(CALL, call=""), replace(CALL, request_sha256=""),
                         replace(CALL, root="different-root"), replace(CALL, target="remote-1")):
            with self.subTest(identity=identity):
                observed = port.check_write(
                    ROW, identity, checked=event(CALL), gate_result=gate(CALL, "abstain", "no-objection"),
                )
                self.assertEqual((observed.decision, observed.reason), ("refuse", "identity-unbound"))

    def test_unavailable_gate_refuses_a_bound_callback(self) -> None:
        port = self.adapter()
        observed = port.check_write(ROW, CALL, checked=event(CALL))
        self.assertEqual((observed.decision, observed.reason), ("refuse", "gate-unavailable"))
        invalid_gate = gate(CALL, "allow", "no-objection")
        for invalid in (invalid_gate, dict(gate(CALL, "refuse", "no-objection")),
                        dict(gate(CALL, "abstain", "no-objection"), version=True),
                        dict(gate(CALL, "abstain", "no-objection"), extra="must-not-echo")):
            with self.subTest(invalid=invalid):
                observed = port.check_write(ROW, CALL, checked=event(CALL), gate_result=invalid)
                self.assertEqual((observed.decision, observed.reason), ("refuse", "gate-unavailable"))
                self.assertNotIn("must-not-echo", repr(observed))

    def test_unobserved_route_cannot_borrow_the_file_callback(self) -> None:
        port = self.adapter()
        for row, checked in (
            (replace(ROW, operation="run_command"), event(CALL)),
            (replace(ROW, capability="delegated"), event(CALL)),
            (replace(ROW, version="1.5.30"), event(CALL)),
            (ROW, event(CALL, "delivery")),
            (ROW, dict(event(CALL), version=1.0)),
            (ROW, dict(event(CALL), toolCall={"args": "must-not-echo"})),
        ):
            with self.subTest(row=row, checked=checked):
                observed = port.check_write(row, CALL, checked=checked, gate_result=gate(CALL, "abstain", "no-objection"))
                self.assertEqual((observed.decision, observed.reason), ("refuse", "route-unqualified"))
                self.assertNotIn("must-not-echo", repr(observed))

    def test_missing_callback_preserves_projection_but_refuses_controlled_write(self) -> None:
        port = self.adapter()
        answer = port.query(fixture_request(), handlers={"project": handle_project})
        self.assertEqual((answer["version"], answer["operation"], answer["decision"]), (1, "project", "ok"))
        self.assertIs(answer["execution_authorized"], False)
        packet = answer["packet"]
        assert packet is not None
        self.assertEqual((packet["task"], packet["qualification"]), ("1.02", "structural_only"))
        observed = port.check_write(ROW, CALL, gate_result=gate(CALL, "abstain", "no-objection"))
        self.assertEqual((observed.decision, observed.reason), ("refuse", "route-unqualified"))
        self.assertIs(observed.controlled_write_ready, False)
        self.assertIsNone(observed.live_level)

    def test_stale_gate_for_different_call_or_composition_cannot_abstain(self) -> None:
        port = self.adapter()
        good = gate(CALL, "abstain", "no-objection")
        for stale in (
            gate(EXCLUDED, "abstain", "no-objection"),
            gate(replace(CALL, request_sha256="2" * 64), "abstain", "no-objection"),
            dict(good, composition=dict(WIRE_ROW, policy_sha256="0" * 64)),
            dict(good, composition=dict(WIRE_ROW, plugin_sha256s=["0" * 64])),
        ):
            with self.subTest(stale=stale):
                observed = port.check_write(ROW, CALL, checked=event(CALL), gate_result=stale)
                self.assertEqual((observed.decision, observed.reason), ("refuse", "binding-drift"))

    def test_result_requires_bound_checked_and_final_records_for_the_same_exact_call(self) -> None:
        port = self.adapter()
        checked, final, result = (event(CALL, phase) for phase in ("checked", "final", "result"))
        self.assertEqual(port.correlate_result(ROW, CALL, checked=checked, final=final, result=result), CALL)
        for mismatched in (
            None, event(CALL, "final"), event(replace(CALL, session="other-session"), "result"),
            event(replace(CALL, root="other-root"), "result"), event(replace(CALL, target="remote-1"), "result"),
            event(replace(CALL, call="other-call"), "result"), event(replace(CALL, request_sha256="2" * 64), "result"),
            dict(result, composition=dict(WIRE_ROW, operation="write_file")),
            dict(result, payload="must-not-echo"),
        ):
            with self.subTest(mismatched=mismatched):
                self.assertIsNone(port.correlate_result(ROW, CALL, checked=checked, final=final, result=mismatched))
        self.assertIsNone(port.correlate_result(ROW, CALL, checked=checked, final=None, result=result))
