"""Bound, synchronous Codex PreToolUse command hook: veto or abstain."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys
from typing import TYPE_CHECKING, BinaryIO, TextIO, cast

if TYPE_CHECKING:
    from bridge.qualification import Composition


type Gate = Callable[[bytes], bytes]

_MAX_EVENT = 4 * 1024 * 1024
_MAX_GATE = 65536
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_HEADERS = ("*** Add File: ", "*** Update File: ", "*** Delete File: ")
_MOVE = "*** Move to: "
_EVENT_FIELDS = frozenset({
    "hook_event_name", "tool_name", "session_id", "turn_id", "tool_use_id", "cwd",
    "workspace_cwd", "tool_target_is_remote", "tool_input", "parent_tool_use_id",
    "model", "permission_mode", "transcript_path",
})
_DENY = {
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "Bridge: operation refused or unqualified",
    },
}


@dataclass(frozen=True)
class BindingPolicy:
    """Resolved by a trusted wrapper, never from event/project data."""

    composition: Composition
    native_session: str
    session: str
    assignment: str
    change: str
    scope: str
    snapshot: str
    workspace: Path
    workdirs: frozenset[Path]
    writable_paths: frozenset[Path]


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _not_json(_token: str) -> object:
    raise ValueError("non-JSON constant")


def _decode(raw: bytes, limit: int) -> dict[str, object]:
    if len(raw) > limit:
        raise ValueError("oversize input")
    value = cast(object, json.loads(raw.decode("utf-8"), object_pairs_hook=_object, parse_constant=_not_json))
    if not isinstance(value, dict):
        raise ValueError("expected JSON object")
    return cast(dict[str, object], value)


def _wire(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")


def _id(value: object) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("unbound identifier")
    return value


def _path(value: object) -> Path:
    if (not isinstance(value, str) or not value.isprintable() or value != value.strip()
            or value.startswith(("~", "//")) or any(c in value for c in ":\\%?#")):
        raise ValueError("unsupported path")
    path = Path(value)
    if str(path) != value or path in (Path("."), Path("/")) or ".." in path.parts:
        raise ValueError("noncanonical path")
    return path


def _composition(policy: BindingPolicy) -> dict[str, object]:
    row = policy.composition
    if (row.harness, row.operation, row.capability) != ("codex", "apply_patch", "local-pre-tool-use"):
        raise ValueError("unqualified composition")
    if (row.adapter_revision is None or not _REVISION.fullmatch(row.adapter_revision)
            or row.plugin_sha256s is None
            or not all(value is not None and _SHA256.fullmatch(value) for value in (
                row.backend_sha256, row.binary_sha256, row.policy_sha256, *row.plugin_sha256s,
            ))):
        raise ValueError("incomplete composition")
    return {
        "harness": row.harness, "version": _id(row.version), "backend_sha256": row.backend_sha256,
        "binary_sha256": row.binary_sha256, "plugin_sha256s": list(row.plugin_sha256s),
        "adapter_revision": row.adapter_revision, "operation": row.operation, "capability": row.capability,
        "policy_sha256": row.policy_sha256, "root": _id(row.root), "target": _id(row.target),
    }


def _patch_paths(command: str) -> list[Path]:
    # Only consume canonical sections, not a permissive scan for path-shaped lines.
    normalized = command.replace("\r\n", "\n")
    lines = normalized.removesuffix("\n").split("\n")
    if "\r" in normalized or "\0" in normalized or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        raise ValueError("unsupported patch wrapper")
    paths: list[Path] = []
    index, end = 1, len(lines) - 1
    while index < end:
        line = lines[index]
        header = next((prefix for prefix in _HEADERS if line.startswith(prefix)), None)
        if header is None:
            raise ValueError("unsupported patch section")
        paths.append(_path(line[len(header):]))
        index += 1
        if header == "*** Add File: ":
            start = index
            while index < end and lines[index].startswith("+"):
                index += 1
            if index == start:
                raise ValueError("missing addition body")
        elif header == "*** Update File: ":
            if index < end and lines[index].startswith(_MOVE):
                paths.append(_path(lines[index][len(_MOVE):]))
                index += 1
            start = index
            while index < end and (lines[index] == "@@" or lines[index].startswith("@@ ")):
                index += 1
                changed = False
                while (index < end and lines[index].startswith((" ", "+", "-"))
                       and not lines[index].lstrip().startswith("***")):
                    changed |= lines[index].startswith(("+", "-"))
                    index += 1
                if not changed:
                    raise ValueError("missing update body")
                if index < end and lines[index] == "*** End of File":
                    index += 1
                    break
            if index == start:
                raise ValueError("missing update hunk")
    if not paths:
        raise ValueError("empty patch")
    return paths


def _directory(path: Path) -> bool:
    return path.is_absolute() and path.resolve(strict=True) == path and path.is_dir()


def _endpoints(command: str, cwd: Path, policy: BindingPolicy) -> list[str]:
    targets = [cwd / path for path in _patch_paths(command)]
    if len(set(targets)) != len(targets):
        raise ValueError("duplicate patch endpoint")
    for target in targets:
        if (target == policy.workspace or not target.is_relative_to(policy.workspace)
                or target not in policy.writable_paths or not _directory(target.parent)):
            raise ValueError("unassigned patch endpoint")
        try:
            info = target.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("aliased or nonregular patch endpoint")
    return [str(target) for target in targets]


def _checked(raw: bytes, launch_cwd: Path, policy: BindingPolicy) -> dict[str, object]:
    event = _decode(raw, _MAX_EVENT)
    if (event.keys() - _EVENT_FIELDS or event.get("hook_event_name") != "PreToolUse"
            or event.get("tool_name") != "apply_patch" or event.get("tool_target_is_remote") is not False
            or event.get("parent_tool_use_id") is not None):
        raise ValueError("unqualified native event")
    if _id(event.get("session_id")) != _id(policy.native_session):
        raise ValueError("native session mismatch")
    workspace, cwd = policy.workspace, _path(event.get("cwd"))
    if (launch_cwd != workspace or not _directory(workspace)
            or ("workspace_cwd" in event and _path(event["workspace_cwd"]) != workspace)
            or not cwd.is_relative_to(workspace) or cwd not in policy.workdirs or not _directory(cwd)):
        raise ValueError("unbound workspace or workdir")
    inputs = event.get("tool_input")
    if not isinstance(inputs, dict):
        raise ValueError("missing patch input")
    args = cast(dict[str, object], inputs)
    if set(args) != {"command"} or not isinstance(command := args["command"], str):
        raise ValueError("unexpected patch arguments")
    targets = _endpoints(command, cwd, policy)
    composition = _composition(policy)
    session = _id(policy.session)
    turn, native_call = _id(event.get("turn_id")), _id(event.get("tool_use_id"))
    call = sha256(b"bridge.codex.call.v1\0" + _wire([session, turn, native_call])).hexdigest()
    request = [
        _id(policy.assignment), _id(policy.change), _id(policy.scope), _id(policy.snapshot),
        call, composition, str(workspace), str(cwd), targets, command,
    ]
    return {
        "version": 1, "kind": "native-event", "phase": "checked", "composition": composition,
        "binding": {
            "session": session, "root": composition["root"], "target": composition["target"], "call": call,
            "request_sha256": sha256(b"bridge.codex.request.v1\0" + _wire(request)).hexdigest(),
        },
    }


def admit(
    raw: bytes, *, launch_cwd: Path, policy: BindingPolicy | None, gate: Gate | None,
) -> bool:
    """True is only no objection; False must be translated to a native veto."""
    if policy is None or gate is None:
        return False
    try:
        event = _checked(raw, launch_cwd, policy)
        payload = _wire(event)
        if len(payload) > _MAX_GATE:
            return False
        reply = _decode(gate(payload), _MAX_GATE)
        return type(reply.get("version")) is int and reply == {
            "version": 1, "kind": "gate-result", "composition": event["composition"], "binding": event["binding"],
            "decision": "abstain", "reason": "no-objection",
        }
    except Exception:
        # The wrapper and gate can fail without exposing native data or diagnostics.
        return False


def run_hook(
    stdin: BinaryIO, stdout: TextIO, *, launch_cwd: Path,
    policy: BindingPolicy | None = None, gate: Gate | None = None,
) -> int:
    """Read one native request and emit silence on abstention or an explicit veto."""
    try:
        if admit(stdin.read(_MAX_EVENT + 1), launch_cwd=launch_cwd, policy=policy, gate=gate):
            return 0
    except OSError:
        pass
    stdout.write(json.dumps(_DENY) + "\n")
    return 0


def main(*, policy: BindingPolicy | None = None, gate: Gate | None = None) -> int:
    """Native stdin/stdout entry; only a trusted wrapper can provide a binding."""
    try:
        cwd = Path.cwd()
    except OSError:
        cwd = Path(".")
    return run_hook(sys.stdin.buffer, sys.stdout, launch_cwd=cwd, policy=policy, gate=gate)


if __name__ == "__main__":
    raise SystemExit(main())
