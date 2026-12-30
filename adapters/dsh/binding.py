"""Bounded metadata adapter for one versioned DSH native write route."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
from typing import Literal, TypedDict, TypeGuard

from bridge.qualification import CallBinding, Composition, qualify

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")

type Gate = Callable[[Composition, CallBinding], bool | None]
type HoldReason = Literal[
    "identity-unbound", "route-unqualified", "binding-drift", "policy-blocked", "gate-unavailable",
]
type Reason = HoldReason | Literal["no-objection"]


class BindingWire(TypedDict):
    session: str
    root: str
    target: str
    call: str
    request_sha256: str


class CompositionWire(TypedDict):
    harness: str
    version: str
    backend_sha256: str
    binary_sha256: str
    plugin_sha256s: list[str]
    adapter_revision: str
    operation: str
    capability: str
    policy_sha256: str
    root: str
    target: str


class NativeEvent(TypedDict):
    version: Literal[1]
    kind: Literal["native-event"]
    phase: Literal["checked", "result"]
    composition: CompositionWire
    binding: BindingWire


class GateResult(TypedDict):
    version: Literal[1]
    kind: Literal["gate-result"]
    composition: CompositionWire
    binding: BindingWire
    decision: Literal["abstain", "refuse"]
    reason: Reason


@dataclass(frozen=True, repr=False)
class Assignment:
    composition: Composition
    assignment_id: str
    change: str
    scope: str
    snapshot: str
    session_id: str
    effective_root: str
    write_paths: frozenset[str]


@dataclass(frozen=True, repr=False)
class WriteIntent:
    composition: Composition
    session_id: str | None
    call_id: str | None
    token: object | None
    effective_root: str | None
    local_fs: bool | None
    target_key: str | None
    display_path: str | None
    arguments_sha256: str | None


@dataclass(frozen=True, repr=False)
class NativeResult:
    composition: Composition
    session_id: str | None
    call_id: str | None
    token: object | None


@dataclass(frozen=True)
class WriteDecision:
    disposition: Literal["hold", "defer"]
    reason: Reason
    _checked: _Checked | None = field(default=None, repr=False)

    @property
    def checked_event(self) -> NativeEvent | None:
        return None if self._checked is None else self._checked.event("checked")

    @property
    def gate_result(self) -> GateResult | None:
        if self._checked is None:
            return None
        return {
            "version": 1, "kind": "gate-result",
            "composition": _composition_wire(self._checked.composition),
            "binding": _binding_wire(self._checked.binding),
            "decision": "abstain" if self.disposition == "defer" else "refuse", "reason": self.reason,
        }

    def result_event(self, result: NativeResult) -> NativeEvent | None:
        """Correlate a terminal notification, not the actual effect or refusal source."""
        checked = self._checked
        if (checked is None or checked.token is not result.token or checked.composition != result.composition
                or (checked.binding.session, checked.binding.call) != (result.session_id, result.call_id)):
            return None
        return checked.event("result")


@dataclass(frozen=True)
class _Checked:
    composition: Composition
    binding: CallBinding
    token: object = field(repr=False)

    def event(self, phase: Literal["checked", "result"]) -> NativeEvent:
        return {
            "version": 1, "kind": "native-event", "phase": phase,
            "composition": _composition_wire(self.composition), "binding": _binding_wire(self.binding),
        }


def _composition_wire(row: Composition) -> CompositionWire:
    # A _Checked row already passed the shared completeness check.
    assert (row.version is not None and row.backend_sha256 is not None and row.binary_sha256 is not None
            and row.plugin_sha256s is not None and row.adapter_revision is not None and row.policy_sha256 is not None)
    return {
        "harness": row.harness, "version": row.version, "backend_sha256": row.backend_sha256,
        "binary_sha256": row.binary_sha256, "plugin_sha256s": list(row.plugin_sha256s),
        "adapter_revision": row.adapter_revision, "operation": row.operation, "capability": row.capability,
        "policy_sha256": row.policy_sha256, "root": row.root, "target": row.target,
    }


def _binding_wire(bound: CallBinding) -> BindingWire:
    return {
        "session": bound.session, "root": bound.root, "target": bound.target,
        "call": bound.call, "request_sha256": bound.request_sha256,
    }


def _identifier(value: str | None) -> TypeGuard[str]:
    return isinstance(value, str) and _ID.fullmatch(value) is not None


def _absolute(value: str | None) -> TypeGuard[str]:
    return isinstance(value, str) and value.startswith("/") and "\0" not in value


def _canonical(path: PurePosixPath, spelling: str) -> bool:
    return path.root == "/" and ".." not in path.parts and path.as_posix() == spelling


def check_write(
    assignment: Assignment, intent: WriteIntent | None, *, gate: Gate | None,
) -> WriteDecision:
    """Check a trusted post-ensure write-intent snapshot without invoking DSH."""
    if intent is None:
        return WriteDecision("hold", "route-unqualified")
    row = intent.composition
    if ((row.harness, row.version, row.operation, row.capability)
            != ("dsh", "0.2.2-rc.4", "write", "direct-local-fs") or intent.local_fs is not True):
        return WriteDecision("hold", "route-unqualified")

    session, call, token = intent.session_id, intent.call_id, intent.token
    root, target, arguments = intent.effective_root, intent.target_key, intent.arguments_sha256
    if (qualify(row).reason == "incomplete-composition"
            or not all(_identifier(value) for value in (
                assignment.assignment_id, assignment.change, assignment.scope,
                assignment.snapshot, assignment.session_id,
            ))
            or not _identifier(session) or not _identifier(call) or token is None
            or not _absolute(root) or not _absolute(target) or not _absolute(intent.display_path)
            or not isinstance(arguments, str) or _SHA256.fullmatch(arguments) is None):
        return WriteDecision("hold", "identity-unbound")

    directory = PurePosixPath(root)
    if (row != assignment.composition or session != assignment.session_id
            or root != assignment.effective_root or not _canonical(directory, root)
            or target != intent.display_path):
        return WriteDecision("hold", "binding-drift")

    request = json.dumps([
        assignment.assignment_id, assignment.change, assignment.scope, assignment.snapshot,
        row.operation, row.root, row.target, root, target, arguments,
    ], ensure_ascii=True, separators=(",", ":")).encode("ascii")
    digest = sha256(b"bridge.dsh.write.v1\0" + request).hexdigest()
    checked = _Checked(row, CallBinding(session, row.root, row.target, call, digest), token)

    path = PurePosixPath(target)
    if not _canonical(path, target) or directory not in path.parents or target not in assignment.write_paths:
        return WriteDecision("hold", "policy-blocked", checked)
    try:
        verdict = None if gate is None else gate(row, checked.binding)
    except Exception:
        verdict = None
    if verdict is True:
        return WriteDecision("defer", "no-objection", checked)
    return WriteDecision("hold", "policy-blocked" if verdict is False else "gate-unavailable", checked)
