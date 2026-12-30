"""Offline BR-TRANSPORT / AC-HERMES-SESSION contrasts."""

from __future__ import annotations

from dataclasses import replace
import importlib.util
import json
from typing import TYPE_CHECKING, cast
import unittest

from bridge.qualification import Composition, Observation, qualify

if TYPE_CHECKING:
    from adapters.hermes import binding as h


ROW = Composition(
    "hermes", "0.21.0", "a" * 64, "b" * 64, ("c" * 64,),
    "d" * 40, "write_file", "fixture-local", "e" * 64, "root-1", "target-1",
)
WIRE_ROW: dict[str, object] = {
    "harness": "hermes", "version": "0.21.0", "backend_sha256": "a" * 64,
    "binary_sha256": "b" * 64, "plugin_sha256s": ["c" * 64],
    "adapter_revision": "d" * 40, "operation": "write_file",
    "capability": "fixture-local", "policy_sha256": "e" * 64,
    "root": "root-1", "target": "target-1",
}
NATIVE = {
    "tool_name": "write_file", "session_id": "native-session",
    "tool_call_id": "native-call", "turn_id": "native-turn",
    "api_request_id": "native-request", "task_id": "native-task",
}
LOCAL: dict[str, object] = {"path": "/fixture/inside", "content": "PRIVATE-FIXTURE"}


def reply(event: h.NativeEvent, decision: str = "abstain", reason: str = "no-objection") -> bytes:
    return json.dumps({
        "version": 1, "kind": "gate-result", "composition": event["composition"],
        "binding": event["binding"], "decision": decision, "reason": reason,
    }).encode()


class HermesAdapterTest(unittest.TestCase):
    def adapter(self):
        if (importlib.util.find_spec("adapters.hermes") is None
                or importlib.util.find_spec("adapters.hermes.binding") is None):
            self.fail("No Hermes decision or correlated transport evidence for the tested behavior")
        from adapters.hermes import binding
        return binding

    def setup_binding(self, *, gate: h.Gate | None = reply, row: Composition = ROW) -> h.HermesBinding:
        port = self.adapter()
        assignment = port.Assignment(
            "assignment-1", "portable-bridge", "scope-1", "snapshot-1",
            row, port.NativeCall(**NATIVE), "session-1", "call-1",
        )

        def resolve(call: h.NativeCall, args: object) -> h.ResolvedRequest | None:
            if call.tool_name != "write_file" or not isinstance(args, dict):
                return None
            fields = cast(dict[object, object], args)
            path = fields.get("path")
            content = fields.get("content")
            if not isinstance(path, str) or not isinstance(content, str):
                return None
            actual = replace(ROW, target="another-target") if path == "/fixture/wrong-target" else ROW
            return port.ResolvedRequest(actual, {"content": content, "path": path}, path == "/fixture/inside")

        return port.HermesBinding(assignment, resolve=resolve, gate=gate)

    def test_ac_hermes_session_the_assigned_local_call_abstains(self) -> None:
        events: list[h.NativeEvent] = []

        def gate(event: h.NativeEvent) -> bytes:
            events.append(event)
            return reply(event)

        binding = self.setup_binding(gate=gate)
        self.assertIsNone(binding.pre_tool_call(**NATIVE, args={
            **LOCAL, "session_id": "FORGED-PAYLOAD-SESSION", "root": "FORGED-PAYLOAD-ROOT",
        }))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0], {
            "version": 1, "kind": "native-event", "phase": "checked", "composition": WIRE_ROW,
            "binding": {
                "session": "session-1", "root": "root-1", "target": "target-1", "call": "call-1",
                "request_sha256": "db3f6525a3cd72279f9145480b329f499841942dfcf4ddfdda1ec268f133b692",
            },
        })
        self.assertEqual(binding.gate_result, json.loads(reply(events[0])))
        self.assertNotIn("PRIVATE-FIXTURE", repr(binding.gate_result))
        self.assertNotIn("native-session", repr(events))

    def test_ac_hermes_session_cross_session_replay_never_gets_the_first_reply(self) -> None:
        calls: list[h.NativeEvent] = []

        def gate(event: h.NativeEvent) -> bytes:
            calls.append(event)
            return reply(event)

        binding = self.setup_binding(gate=gate)
        self.assertIsNone(binding.pre_tool_call(**NATIVE, args=LOCAL))
        other = {**NATIVE, "session_id": "second-native-session"}
        self.assertEqual(binding.pre_tool_call(**other, args=LOCAL), {
            "action": "block", "message": "Portable Bridge: binding-drift",
        })
        self.assertIsNone(binding.observe_result(self.adapter().NativeCall(**other), ROW))
        self.assertEqual(len(calls), 1)

    def test_ac_hermes_session_cross_session_replay_preserves_pending_result(self) -> None:
        port = self.adapter()
        calls: list[h.NativeEvent] = []
        effects: list[str] = []

        def gate(event: h.NativeEvent) -> bytes:
            calls.append(event)
            return reply(event)

        binding = self.setup_binding(gate=gate)

        def dispatch(
            native: dict[str, str], *, native_permits: bool,
        ) -> tuple[h.Block | None, h.NativeEvent | None]:
            directive = binding.pre_tool_call(**native, args=LOCAL)
            if directive is not None or not native_permits:
                return directive, None
            final = binding.check_final(port.NativeCall(**native), LOCAL)
            if final.directive is None:
                effects.append(native["session_id"])
            return final.directive, final.event

        directive, final = dispatch(NATIVE, native_permits=True)
        self.assertIsNone(directive)
        self.assertEqual(len(calls), 1)
        self.assertEqual(final, {**calls[0], "phase": "final"})
        self.assertEqual(effects, ["native-session"])

        other = {**NATIVE, "session_id": "second-native-session"}
        self.assertEqual(dispatch(other, native_permits=True), ({
            "action": "block", "message": "Portable Bridge: binding-drift",
        }, None))
        self.assertEqual(len(calls), 1)
        self.assertEqual(effects, ["native-session"])
        self.assertIsNone(binding.observe_result(port.NativeCall(**other), ROW))

        first = port.NativeCall(**NATIVE)
        self.assertEqual(binding.observe_result(first, ROW), {**calls[0], "phase": "result"})
        self.assertIsNone(binding.observe_result(first, ROW))

    def test_repeated_native_call_invalidates_pending_result_correlation(self) -> None:
        binding = self.setup_binding()
        call = self.adapter().NativeCall(**NATIVE)
        self.assertIsNone(binding.pre_tool_call(**NATIVE, args=LOCAL))
        self.assertIsNone(binding.check_final(call, LOCAL).directive)
        self.assertEqual(binding.pre_tool_call(**NATIVE, args=LOCAL), {
            "action": "block", "message": "Portable Bridge: binding-drift",
        })
        self.assertIsNone(binding.gate_result)
        self.assertIsNone(binding.observe_result(call, ROW))

    def test_ac_hermes_session_preserves_native_refusal_without_execution(self) -> None:
        binding = self.setup_binding()
        effects: list[str] = []

        def fixture_dispatch(*, native_permits: bool) -> str:
            directive = binding.pre_tool_call(**NATIVE, args=LOCAL)
            if directive is not None:
                return "bridge-refused"
            if not native_permits:
                return "native-refused"
            effects.append("ran")
            return "accepted"

        self.assertEqual(fixture_dispatch(native_permits=False), "native-refused")
        self.assertEqual(effects, [])

    def test_ac_hermes_session_holds_out_of_scope_operands(self) -> None:
        binding = self.setup_binding(gate=lambda _: self.fail("Out-of-scope input reached the gate"))
        self.assertEqual(binding.pre_tool_call(**NATIVE, args={**LOCAL, "path": "/fixture/outside"}), {
            "action": "block", "message": "Portable Bridge: policy-blocked",
        })
        result = binding.gate_result
        assert result is not None
        self.assertEqual((result["decision"], result["reason"]), ("refuse", "policy-blocked"))

    def test_missing_native_identity_never_uses_payload_identity(self) -> None:
        for field in ("session_id", "tool_call_id", "turn_id", "api_request_id", "task_id"):
            with self.subTest(field=field):
                binding = self.setup_binding()
                self.assertEqual(binding.pre_tool_call(**{**NATIVE, field: ""}, args={**LOCAL, **NATIVE}), {
                    "action": "block", "message": "Portable Bridge: identity-unbound",
                })
                self.assertIsNone(binding.gate_result)

    def test_unobserved_route_or_incomplete_composition_cannot_abstain(self) -> None:
        binding = self.setup_binding()
        self.assertEqual(binding.pre_tool_call(**NATIVE, args={"opaque": "not mapped"}), {
            "action": "block", "message": "Portable Bridge: route-unqualified",
        })
        self.assertIsNone(binding.gate_result)
        binding = self.setup_binding(row=replace(ROW, plugin_sha256s=None))
        self.assertEqual(binding.pre_tool_call(**NATIVE, args=LOCAL), {
            "action": "block", "message": "Portable Bridge: route-unqualified",
        })
        self.assertIsNone(binding.gate_result)
        report = qualify(ROW, contract_level=1, observed=Observation("fixture", ROW, ROW))
        self.assertEqual((report.live_level, report.reason, report.execution_authorized),
                         (None, "fixture-only", False))

    def test_drift_in_native_target_or_call_holds_before_gate(self) -> None:
        for kwargs, args in ((NATIVE, {**LOCAL, "path": "/fixture/wrong-target"}),
                             ({**NATIVE, "tool_name": "patch"}, LOCAL),
                             ({**NATIVE, "tool_call_id": "other-call"}, LOCAL)):
            with self.subTest(tool=kwargs["tool_name"], call=kwargs["tool_call_id"], path=args["path"]):
                binding = self.setup_binding(gate=lambda _: self.fail("Drift reached the gate"))
                self.assertEqual(binding.pre_tool_call(**kwargs, args=args), {
                    "action": "block", "message": "Portable Bridge: binding-drift",
                })
                self.assertIsNone(binding.gate_result)

    def test_ac_hermes_session_fails_closed_without_exact_gate_reply(self) -> None:
        def unavailable(_: h.NativeEvent) -> bytes:
            raise TimeoutError("PRIVATE-FIXTURE")

        def stale(event: h.NativeEvent) -> bytes:
            return reply({**event, "binding": {**event["binding"], "call": "other-call"}})

        gates: tuple[h.Gate | None, ...] = (
            None, unavailable, stale, lambda _: b"not JSON",
            lambda event: reply(event).replace(b'"version": 1', b'"version": true'),
            lambda event: reply(event).replace(b'"version": 1', b'"version": 1, "version": 1'),
            lambda event: reply(event, "abstain", "policy-blocked"),
        )
        for gate in gates:
            with self.subTest(gate=gate):
                binding = self.setup_binding(gate=gate)
                self.assertEqual(binding.pre_tool_call(**NATIVE, args=LOCAL), {
                    "action": "block", "message": "Portable Bridge: gate-unavailable",
                })
                result = binding.gate_result
                assert result is not None
                self.assertEqual((result["decision"], result["reason"]), ("refuse", "gate-unavailable"))

    def test_gate_refusal_maps_to_an_explicit_host_block(self) -> None:
        binding = self.setup_binding(gate=lambda event: reply(event, "refuse", "policy-blocked"))
        self.assertEqual(binding.pre_tool_call(**NATIVE, args=LOCAL), {
            "action": "block", "message": "Portable Bridge: policy-blocked",
        })

    def test_result_requires_final_operands_and_is_single_use(self) -> None:
        binding = self.setup_binding()
        call = self.adapter().NativeCall(**NATIVE)
        self.assertIsNone(binding.pre_tool_call(**NATIVE, args=LOCAL))
        self.assertIsNone(binding.observe_result(call, ROW))
        final = binding.check_final(call, {"content": "PRIVATE-FIXTURE", "path": "/fixture/inside"})
        self.assertIsNone(final.directive)
        assert final.event is not None
        self.assertEqual(final.event["phase"], "final")
        self.assertIsNone(binding.observe_result(replace(call, turn_id="other-turn"), ROW))
        self.assertIsNone(binding.observe_result(call, replace(ROW, capability="other-route")))
        self.assertEqual(binding.observe_result(call, ROW), {**final.event, "phase": "result"})
        self.assertIsNone(binding.observe_result(call, ROW))

    def test_changed_final_operand_is_not_mistaken_for_checked_input(self) -> None:
        binding = self.setup_binding()
        call = self.adapter().NativeCall(**NATIVE)
        self.assertIsNone(binding.pre_tool_call(**NATIVE, args=LOCAL))
        result = binding.gate_result
        assert result is not None
        self.assertEqual(result["decision"], "abstain")
        final = binding.check_final(call, {**LOCAL, "content": "changed by middleware"})
        self.assertEqual(final.directive, {"action": "block", "message": "Portable Bridge: binding-drift"})
        assert final.event is not None
        self.assertNotEqual(final.event["binding"]["request_sha256"], result["binding"]["request_sha256"])
        self.assertIsNone(binding.observe_result(call, ROW))
