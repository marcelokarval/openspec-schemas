"""Portable Bridge v1 query interface. A request is data, not a trust grant."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
import json
import math
import re
import sys
from typing import Literal, NoReturn, TypedDict, cast

from bridge.planning import Intent, qualify_route

type JSONValue = None | bool | int | float | str | list[JSONValue] | dict[str, JSONValue]
type JSONObject = dict[str, JSONValue]
type Operation = Literal[
    "doctor", "classify", "inspect", "plan", "validate", "resolve",
    "project", "preflight", "candidate", "verify", "audit",
]
type Role = Literal["executor", "reviewer", "qa"]
type Decision = Literal["ok", "error", "unavailable"]
type ErrorCode = Literal[
    "missing_input", "invalid_input", "invalid_json", "unknown_field",
    "unsupported_version", "unsupported_operation", "operation_unavailable",
    "stale_snapshot", "budget_exceeded", "policy_blocked", "invalid_result", "handler_failed",
]
type Handler = Callable[[Request], Outcome]

OPERATIONS: tuple[Operation, ...] = (
    "doctor", "classify", "inspect", "plan", "validate", "resolve",
    "project", "preflight", "candidate", "verify", "audit",
)
_ROLES: tuple[Role, ...] = ("executor", "reviewer", "qa")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
# Match the task DAG's literal ID grammar without importing the bundle.
_TASK = re.compile(r"[0-9]+\.[0-9]+")
_REQUEST_FIELDS = frozenset(("version", "operation", "change", "scope", "snapshot", "task", "role", "inputs"))
_ERROR_CODES: tuple[ErrorCode, ...] = (
    "missing_input", "invalid_input", "invalid_json", "unknown_field",
    "unsupported_version", "unsupported_operation", "operation_unavailable",
    "stale_snapshot", "budget_exceeded", "policy_blocked", "invalid_result", "handler_failed",
)


@dataclass(frozen=True)
class Request:
    """Validated v1 envelope; `inputs` is operation-specific, untrusted JSON."""

    version: Literal[1]
    operation: Operation
    change: str | None
    scope: str
    snapshot: str | None
    task: str | None
    role: Role | None
    inputs: JSONObject


@dataclass(frozen=True)
class Outcome:
    """A trusted read-only handler's result; only project may return a packet."""

    provenance: str
    data: JSONObject = field(default_factory=dict)
    packet: JSONObject | None = None


class OperationError(Exception):
    """Expected failure from a trusted handler, without payload or authority."""

    def __init__(self, code: ErrorCode, field: str, message: str) -> None:
        if code not in _ERROR_CODES or not field.strip() or not message.strip():
            raise ValueError("invalid operation diagnostic")
        super().__init__(message)
        self.code: ErrorCode = code
        self.field = field
        self.message = message


def unavailable_operation() -> OperationError:
    """An optional distribution lacks a qualified handler for this operation."""
    return OperationError(
        "operation_unavailable", "operation", "Use a Bridge distribution with a qualified handler for this operation.",
    )


class Reason(TypedDict):
    code: ErrorCode
    field: str
    message: str


class Result(TypedDict):
    version: Literal[1]
    operation: Operation | None
    change: str | None
    scope: str | None
    snapshot: str | None
    task: str | None
    role: Role | None
    decision: Decision
    reasons: list[Reason]
    provenance: str
    execution_authorized: Literal[False]
    data: JSONObject | None
    packet: JSONObject | None


def _json_value(raw: object) -> JSONValue:
    # Native callers get the same data model as the JSON decoder, not arbitrary
    # Python objects or collections that can run code during validation.
    if raw is None or isinstance(raw, (bool, int, str)) and type(raw) in (bool, int, str):
        return raw
    if isinstance(raw, float) and type(raw) is float and math.isfinite(raw):
        return raw
    if type(raw) is list:
        return [_json_value(value) for value in cast(list[object], raw)]
    if type(raw) is dict:
        result: JSONObject = {}
        for key, value in cast(dict[object, object], raw).items():
            if not isinstance(key, str) or type(key) is not str:
                raise ValueError("not a JSON object key")
            result[key] = _json_value(value)
        return result
    raise ValueError("not a JSON value")


def _object(raw: object, name: str) -> JSONObject:
    try:
        if type(raw) is dict:
            return cast(JSONObject, _json_value(cast(dict[object, object], raw)))
    except (ValueError, RecursionError):
        pass
    raise OperationError("invalid_input", name, "Supply a JSON object with finite values and string keys.")


def _required(raw: JSONObject, name: str) -> JSONValue:
    if name not in raw:
        raise OperationError("missing_input", name, f"Supply {name} in the request.")
    return raw[name]


def _literal(raw: JSONValue, name: str, rule: re.Pattern[str], *, required: bool) -> str | None:
    if raw is None:
        if required:
            raise OperationError("missing_input", name, f"Supply a literal {name}.")
        return None
    if not isinstance(raw, str) or rule.fullmatch(raw) is None:
        raise OperationError("invalid_input", name, f"Use a literal {name} matching {rule.pattern}.")
    return raw


def _request(raw: object) -> Request:
    request = _object(raw, "request")
    if request.keys() - _REQUEST_FIELDS:
        raise OperationError("unknown_field", "request", "Use only the v1 request fields.")
    version = _required(request, "version")
    if type(version) is not int:
        raise OperationError("invalid_input", "version", "Use the JSON integer 1.")
    if version != 1:
        raise OperationError("unsupported_version", "version", "Use request version 1.")
    operation = _required(request, "operation")
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise OperationError("unsupported_operation", "operation", "Choose one of: " + ", ".join(OPERATIONS) + ".")
    change = _literal(_required(request, "change"), "change", _IDENTIFIER, required=operation != "doctor")
    scope = _literal(_required(request, "scope"), "scope", _IDENTIFIER, required=True)
    snapshot = _literal(_required(request, "snapshot"), "snapshot", _IDENTIFIER, required=operation == "project")
    task = _literal(request.get("task"), "task", _TASK, required=operation == "project")
    role = request.get("role")
    if role is None and operation == "project":
        raise OperationError("missing_input", "role", "Supply executor, reviewer, or qa as the literal role.")
    if role is not None and (not isinstance(role, str) or role not in _ROLES):
        raise OperationError("invalid_input", "role", "Use executor, reviewer, or qa as the literal role.")
    inputs = request.get("inputs", {})
    if not isinstance(inputs, dict):
        raise OperationError("invalid_input", "inputs", "Supply operation inputs as a JSON object.")
    assert scope is not None
    return Request(1, operation, change, scope, snapshot, task, role, inputs)


def _classify(request: Request) -> Outcome:
    if request.inputs.keys() - {"kind"}:
        raise OperationError("unknown_field", "inputs", "Classify accepts only inputs.kind.")
    kind = request.inputs.get("kind")
    if kind is None:
        raise OperationError("missing_input", "inputs.kind", "Supply the classified intent kind.")
    if kind not in ("question", "diagnosis", "editorial", "change"):
        raise OperationError("invalid_input", "inputs.kind", "Use question, diagnosis, editorial, or change.")
    route = qualify_route(Intent(kind))
    return Outcome(
        provenance="bridge.planning",
        data={"route": route.route, "operation": route.operation, "work": route.work, "stop_at": route.stop_at},
    )


def _envelope(request: Request | None, error: OperationError | None, outcome: Outcome | None = None) -> Result:
    decision: Decision = "ok"
    reasons: list[Reason] = []
    if error is not None:
        decision = "unavailable" if error.code == "operation_unavailable" else "error"
        reasons.append(Reason(code=error.code, field=error.field, message=error.message))
    return {
        "version": 1,
        "operation": request.operation if request else None,
        "change": request.change if request else None,
        "scope": request.scope if request else None,
        "snapshot": request.snapshot if request else None,
        "task": request.task if request else None,
        "role": request.role if request else None,
        "decision": decision,
        "reasons": reasons,
        "provenance": outcome.provenance if outcome else "bridge.interface",
        "execution_authorized": False,
        "data": outcome.data if outcome else None,
        "packet": outcome.packet if outcome else None,
    }


def _outcome(request: Request, outcome: object) -> Outcome:
    try:
        if not isinstance(outcome, Outcome) or not _IDENTIFIER.fullmatch(outcome.provenance):
            raise ValueError("invalid provenance")
        data = _object(outcome.data, "data")
        packet = None if outcome.packet is None else _object(outcome.packet, "packet")
        if (request.operation == "project" and not packet) or (request.operation != "project" and packet is not None):
            raise ValueError("invalid packet")
    except (OperationError, ValueError, TypeError) as exc:
        raise OperationError("invalid_result", "handler", "Supply a v1-compatible read-only handler result.") from exc
    return Outcome(outcome.provenance, data, packet)


def dispatch(raw: object, *, handlers: Mapping[Operation, Handler] | None = None) -> Result:
    """Evaluate one v1 request using only core or explicitly supplied trusted handlers.

    Bindings are host code, not document configuration. Handlers must be
    read-only predicates; there is no execution callback or authority in this API.
    """
    try:
        request = _request(raw)
    except OperationError as error:
        return _envelope(None, error)
    if request.operation == "classify":
        handler = _classify
    else:
        handler = handlers.get(request.operation) if handlers is not None else None
    if handler is None:
        return _envelope(request, unavailable_operation())
    try:
        return _envelope(request, None, _outcome(request, handler(request)))
    except OperationError as error:
        return _envelope(request, error)
    except Exception:
        return _envelope(request, OperationError(
            "handler_failed", "handler", "Ask the Bridge maintainer to check the trusted handler.",
        ))


def exit_status(result: Result) -> int:
    """Zero is a query success, never authorization to execute."""
    return 0 if result["decision"] == "ok" else 1


def _json_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(_text: str) -> None:
    raise ValueError("non-finite JSON number")


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise OperationError("invalid_input", "arguments", "Use --format json or --format text; send one request on stdin.")


class _Arguments(argparse.Namespace):
    format: Literal["json", "text"]


def _render_text(result: Result) -> str:
    lines = [f'{result["operation"] or "bridge"}: {result["decision"]}']
    lines.extend(f'{reason["field"]}: {reason["message"]}' for reason in result["reasons"])
    if result["decision"] == "ok":
        lines.append("Read-only query; execution is not authorized.")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, *, handlers: Mapping[Operation, Handler] | None = None) -> int:
    """Read one UTF-8 v1 request on stdin and emit one result on stdout."""
    parser = _Parser(allow_abbrev=False, description=main.__doc__)
    parser.add_argument("--format", choices=("json", "text"), default="json")
    try:
        args = parser.parse_args(argv, namespace=_Arguments())
    except OperationError as error:
        result = _envelope(None, error)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return exit_status(result)
    try:
        raw = cast(object, json.loads(
            sys.stdin.buffer.read().decode("utf-8"),
            object_pairs_hook=_json_pairs,
            parse_constant=_invalid_constant,
        ))
    except (OSError, ValueError, RecursionError):
        result = _envelope(None, OperationError("invalid_json", "request", "Send one UTF-8 JSON request with unique keys."))
    else:
        result = dispatch(raw, handlers=handlers)
    print(_render_text(result) if args.format == "text" else json.dumps(result, sort_keys=True, allow_nan=False))
    return exit_status(result)
