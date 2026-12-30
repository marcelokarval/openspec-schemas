"""Single-call Hermes transport, embedded by a trusted native route owner."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
import json
import re
from threading import Lock
from typing import Literal, TypedDict, cast

from bridge.qualification import CallBinding, Composition, qualify


type Reason = Literal[
    "policy-blocked", "identity-unbound", "gate-unavailable", "route-unqualified", "binding-drift",
]
type Phase = Literal["checked", "final", "result"]


class Block(TypedDict):
    action: Literal["block"]
    message: str


class BoundRequest(TypedDict):
    session: str
    root: str
    target: str
    call: str
    request_sha256: str


class NativeEvent(TypedDict):
    version: Literal[1]
    kind: Literal["native-event"]
    phase: Phase
    composition: dict[str, object]
    binding: BoundRequest


class GateResult(TypedDict):
    version: Literal[1]
    kind: Literal["gate-result"]
    composition: dict[str, object]
    binding: BoundRequest
    decision: Literal["abstain", "refuse"]
    reason: Reason | Literal["no-objection"]


@dataclass(frozen=True, repr=False)
class NativeCall:
    tool_name: str
    session_id: str
    tool_call_id: str
    turn_id: str
    api_request_id: str
    task_id: str


@dataclass(frozen=True)
class Assignment:
    assignment: str
    change: str
    scope: str
    snapshot: str
    composition: Composition
    expected: NativeCall
    session: str
    call: str


@dataclass(frozen=True)
class ResolvedRequest:
    """Fresh native composition and normalized JSON operands, local to the embedding."""

    composition: Composition
    effective_args: dict[str, object] = field(repr=False)
    in_scope: bool


@dataclass(frozen=True)
class FinalCheck:
    directive: Block | None
    event: NativeEvent | None = None


type Resolver = Callable[[NativeCall, object], ResolvedRequest | None]
type Gate = Callable[[NativeEvent], bytes]

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_REFUSALS: tuple[Reason, ...] = (
    "policy-blocked", "identity-unbound", "gate-unavailable", "route-unqualified", "binding-drift",
)


def _block(reason: Reason) -> Block:
    return {"action": "block", "message": f"Portable Bridge: {reason}"}


def _present(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _event(row: Composition, binding: CallBinding, phase: Phase) -> NativeEvent:
    assert row.plugin_sha256s is not None
    return {
        "version": 1, "kind": "native-event", "phase": phase,
        "composition": {
            "harness": row.harness, "version": row.version, "backend_sha256": row.backend_sha256,
            "binary_sha256": row.binary_sha256, "plugin_sha256s": list(row.plugin_sha256s),
            "adapter_revision": row.adapter_revision, "operation": row.operation,
            "capability": row.capability, "policy_sha256": row.policy_sha256,
            "root": row.root, "target": row.target,
        },
        "binding": {
            "session": binding.session, "root": binding.root, "target": binding.target,
            "call": binding.call, "request_sha256": binding.request_sha256,
        },
    }


def _gate_result(event: NativeEvent, reason: Reason | None) -> GateResult:
    return {
        "version": 1, "kind": "gate-result", "composition": event["composition"],
        "binding": event["binding"], "decision": "abstain" if reason is None else "refuse",
        "reason": "no-objection" if reason is None else reason,
    }


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate gate key")
    return result


def _gate_reason(gate: Gate | None, event: NativeEvent) -> Reason | None:
    if gate is not None:
        try:
            raw = gate(deepcopy(event))
            if len(raw) <= 65536:
                reply = cast(object, json.loads(raw.decode("utf-8"), object_pairs_hook=_unique))
                if isinstance(reply, dict):
                    decoded = cast(dict[str, object], reply)
                    if type(decoded.get("version")) is int:
                        for reason in (None, *_REFUSALS):
                            if decoded == _gate_result(event, reason):
                                return reason
        except Exception:
            # A hook exception is not a Hermes denial; return an explicit block below.
            pass
    return "gate-unavailable"


class HermesBinding:
    """One outstanding assignment and one use; never creates host permission."""

    def __init__(self, assignment: Assignment, *, resolve: Resolver, gate: Gate | None) -> None:
        self._assignment = assignment
        self._resolve = resolve
        self._gate = gate
        self._lock = Lock()
        self._used = False
        self._checked: CallBinding | None = None
        self._final: CallBinding | None = None
        self._gate_result: GateResult | None = None

    @property
    def gate_result(self) -> GateResult | None:
        """Last bound admission decision, not an outstanding grant or live receipt."""
        with self._lock:
            return deepcopy(self._gate_result)

    def _identity_reason(self, call: NativeCall) -> Reason | None:
        assignment = self._assignment
        required = (call.tool_name, call.session_id, call.tool_call_id, call.turn_id, call.api_request_id,
                    call.task_id)
        if (not all(map(_present, required))
                or call.task_id == "default"
                or not all(_ID.fullmatch(value) for value in (
                    assignment.assignment, assignment.change, assignment.scope, assignment.snapshot,
                    assignment.session, assignment.call,
                ))):
            return "identity-unbound"
        if call != assignment.expected or call.tool_name != assignment.composition.operation:
            return "binding-drift"
        return None

    def _operand(self, call: NativeCall, args: object) -> tuple[CallBinding | None, Reason | None]:
        assignment = self._assignment
        row = assignment.composition
        if row.harness != "hermes" or qualify(row).reason == "incomplete-composition":
            return None, "route-unqualified"
        try:
            resolved = self._resolve(call, args)
            if resolved is None or type(resolved.in_scope) is not bool:
                return None, "route-unqualified"
            if resolved.composition != row:
                return None, "binding-drift"
            normalized = json.dumps([
                assignment.assignment, assignment.change, assignment.scope, assignment.snapshot,
                call.tool_name, resolved.effective_args,
            ], ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))
        except Exception:
            return None, "route-unqualified"
        digest = sha256(b"bridge.hermes.request.v1\0" + normalized.encode("ascii")).hexdigest()
        binding = CallBinding(assignment.session, row.root, row.target, assignment.call, digest)
        return binding, None if resolved.in_scope else "policy-blocked"

    def pre_tool_call(
        self, *, tool_name: str = "", args: object = None, session_id: str = "",
        tool_call_id: str = "", turn_id: str = "", api_request_id: str = "", task_id: str = "",
        **_native_extras: object,
    ) -> Block | None:
        """Hermes hook response: explicit block or None, never approve or modify."""
        call = NativeCall(tool_name, session_id, tool_call_id, turn_id, api_request_id, task_id)
        reason = self._identity_reason(call)
        if reason is not None:
            return _block(reason)
        with self._lock:
            if self._used:
                self._checked = self._final = self._gate_result = None
                return _block("binding-drift")
            self._used = True
            binding, reason = self._operand(call, args)
            if binding is None:
                return _block(reason or "route-unqualified")
            event = _event(self._assignment.composition, binding, "checked")
            if reason is None:
                reason = _gate_reason(self._gate, event)
            self._gate_result = _gate_result(event, reason)
            if reason is not None:
                return _block(reason)
            self._checked = binding
            return None

    def check_final(self, call: NativeCall, args: object) -> FinalCheck:
        """Check again at a trusted final pre-effect boundary, not in a post hook."""
        reason = self._identity_reason(call)
        if reason is not None:
            return FinalCheck(_block(reason))
        with self._lock:
            checked, self._checked = self._checked, None
            if checked is None:
                self._final = None
                return FinalCheck(_block("binding-drift"))
            binding, reason = self._operand(call, args)
            if binding is None:
                return FinalCheck(_block(reason or "route-unqualified"))
            event = _event(self._assignment.composition, binding, "final")
            if reason is not None or binding != checked:
                return FinalCheck(_block(reason or "binding-drift"), event)
            self._final = binding
            return FinalCheck(None, event)

    def observe_result(self, call: NativeCall, composition: Composition) -> NativeEvent | None:
        """Correlate a trusted terminal observation. No result body enters the adapter."""
        if self._identity_reason(call) is not None or composition != self._assignment.composition:
            return None
        with self._lock:
            final, self._final = self._final, None
            return _event(composition, final, "result") if final is not None else None
