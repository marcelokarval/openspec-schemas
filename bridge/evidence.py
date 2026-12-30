"""Grade independently acquired portable evidence; never acquire or execute it.

The embedding coordinator is the trust boundary. It freezes expectations from
the accepted role packets and independent oracles, and normalizes only fields
observed by qualified sources. Workspace files, worker claims, CLI JSON and
the shape of these records cannot qualify either input. This module does not
grant work, dispatch roles, qualify hosts, or run verification.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
from typing import TYPE_CHECKING, Literal, TypeAlias

if TYPE_CHECKING:
    from bridge_guard import PortableContext, PortableFirstPass, PortableTask


Role: TypeAlias = Literal["executor", "reviewer", "qa", "verifier"]
Source: TypeAlias = Literal["coordinator", "native", "nested", "read", "worker", "outer", "unknown"]
Kind: TypeAlias = Literal[
    "preflight", "assignment", "delivery", "load", "invoke", "exercise", "test_edit", "red",
    "production_edit", "green", "baseline", "characterization", "result", "freeze", "verify",
    "retrospective", "reverify", "external_approval", "external_action", "external_readback",
]

_ROLES = ("executor", "reviewer", "qa")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_TERMINAL = frozenset(("verify", "retrospective", "reverify"))


@dataclass(frozen=True)
class Candidate:
    root: Path
    change: Path
    snapshot: str
    round: str
    candidate: str
    revision: str


@dataclass(frozen=True)
class Assignment:
    id: str
    candidate: Candidate
    task: str | None
    role: Role
    actor: str
    session: str


@dataclass(frozen=True)
class Disposition:
    path: str
    owner: str
    decision: str
    reference: str


@dataclass(frozen=True)
class Preflight:
    grant: str
    authorized: bool
    strict: bool
    status: str
    base: str
    snapshot: str
    manifest_sha256: str
    dispositions: tuple[Disposition, ...]


@dataclass(frozen=True)
class Result:
    """Independently comparable normalized output and nested process status."""

    exit_code: int
    output: str
    checks: int = 0
    failed_assertions: int = 0
    errors: int = 0


@dataclass(frozen=True)
class Command:
    argv: tuple[str, ...]
    result: Result


@dataclass(frozen=True)
class Skill:
    id: str
    sha256: str
    invocation_required: bool
    exercise: Command


@dataclass(frozen=True)
class TestProof:
    mode: Literal["red_green", "characterization"]
    before: Command
    after: Command
    test_path: str | None = None
    implementation_path: str | None = None


@dataclass(frozen=True)
class ExternalProof:
    """Coordinator-qualified scope and independent oracles, not a grant by themselves."""

    grant: str
    task: str
    operation: str
    target: str
    revision: str
    rule_scenarios: tuple[tuple[str, str], ...]
    action: Command
    readback: Command


@dataclass(frozen=True)
class RoleProof:
    assignment: Assignment
    skills: tuple[Skill, ...]
    none_reason: str | None
    outcome: Command
    tests: TestProof | None = None
    external: ExternalProof | None = None


@dataclass(frozen=True)
class Expected:
    """Independent expectations, not fields copied from returned evidence."""

    candidate: Candidate
    preflight: Preflight
    roles: tuple[RoleProof, ...]
    verifier: Assignment
    verify: Command
    report_sha256: tuple[str, str]
    retrospective_sha256: str | None
    first_call_id: str
    owner_scope: tuple[str, ...]


@dataclass(frozen=True)
class Validation:
    preparation_sha256: str
    first_call_id: str
    ids: frozenset[str]

    def approval(self) -> tuple[str, str]:
        """Return the standalone guard's approval wire, not a portable grant."""
        return self.preparation_sha256, self.first_call_id


@dataclass(frozen=True)
class Call:
    id: str
    assignment: Assignment
    order: int
    argv: tuple[str, ...]


@dataclass(frozen=True)
class Completion:
    call: Call
    call_id: str
    completed: bool
    result: Result


@dataclass(frozen=True)
class Event:
    id: str
    order: int
    assignment: Assignment
    kind: Kind
    source: Source
    detail: tuple[str, ...] = ()
    completion: Completion | None = None


@dataclass(frozen=True)
class Observed:
    """Normalized observations supplied by the coordinator in event order."""

    preflight: Preflight
    events: tuple[Event, ...]


class Rejected(ValueError):
    """A bounded reason, without private arguments or raw observation data."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise Rejected(reason)


def _present(value: str) -> bool:
    return bool(value.strip()) and "\0" not in value


def _command(command: Command, *, red: bool = False, tests: bool = False) -> None:
    result = command.result
    _require(bool(command.argv) and all(_present(part) for part in command.argv)
             and _present(result.output), "command")
    counts = (result.exit_code, result.checks, result.failed_assertions, result.errors)
    _require(all(type(count) is int and count >= 0 for count in counts)
             and result.errors == 0 and result.failed_assertions <= result.checks
             and (not tests or result.checks > 0), "result")
    _require((result.exit_code != 0 and result.failed_assertions > 0) if red
             else (result.exit_code == 0 and result.failed_assertions == 0), "result")


class _Events:
    def __init__(self, observed: Observed, used_ids: frozenset[str]) -> None:
        self._events: dict[tuple[str, Kind, tuple[str, ...]], Event] = {}
        self.ids: set[str] = set()
        self._used = used_ids
        orders: set[int] = set()
        previous = 0
        for event in observed.events:
            self.reserve(event.id)
            _require(type(event.order) is int and event.order > previous and event.order not in orders, "order")
            orders.add(event.order)
            previous = event.order
            if event.completion is not None:
                call = event.completion.call
                self.reserve(call.id)
                _require(type(call.order) is int and 0 < call.order < event.order and call.order not in orders,
                         "order")
                orders.add(call.order)
            key = (event.assignment.id, event.kind, event.detail)
            _require(key not in self._events, "replay")
            self._events[key] = event

    def reserve(self, identifier: str) -> None:
        _require(_present(identifier) and identifier not in self.ids and identifier not in self._used, "replay")
        self.ids.add(identifier)

    def has(self, assignment: Assignment, kind: Kind, detail: tuple[str, ...]) -> bool:
        return (assignment.id, kind, detail) in self._events

    def take(self, assignment: Assignment, kind: Kind, source: Source, after: int, *,
             detail: tuple[str, ...] = (), command: Command | None = None) -> int:
        event = self._events.pop((assignment.id, kind, detail), None)
        if event is None:
            raise Rejected(f"missing_{kind}")
        _require(event.assignment == assignment, "assignment")
        _require(event.source == source, f"unsupported_{kind}")
        _require(event.order > after, "order")
        execution = event.completion
        if command is None:
            _require(execution is None, "unexpected_completion")
        else:
            if execution is None or execution.completed is not True:
                raise Rejected("incomplete_command")
            call = execution.call
            _require(call.order > after, "order")
            _require(execution.call_id == call.id and call.assignment == assignment, "correlation")
            _require(call.argv == command.argv, "command")
            _require(execution.result == command.result
                     and all(type(value) is int for value in (
                         execution.result.exit_code, execution.result.checks,
                         execution.result.failed_assertions, execution.result.errors)), "result")
        return event.order

    def finish(self) -> frozenset[str]:
        _require(not self._events, "unexpected_events")
        return frozenset(self.ids)


def _external(events: _Events, assignment: Assignment, proof: ExternalProof, task: PortableTask, *,
              preflight_grant: str, assigned: int, exercised: int) -> int:
    _require(not task.characterization and not task.writes and proof.task == task.task
             and _present(proof.operation) and _present(proof.target)
             and _REVISION.fullmatch(proof.revision) is not None, "external_scope")
    pairs = task.rule_scenarios
    _require(bool(pairs) and tuple(sorted(proof.rule_scenarios)) == pairs, "external_rules")
    _require(_present(proof.grant) and proof.grant != preflight_grant, "external_grant")
    events.reserve(proof.grant)
    _command(proof.action)
    _command(proof.readback)
    scope = (proof.grant, proof.task, proof.operation, proof.target, proof.revision,
             *(part for pair in pairs for part in pair))
    approval = events.take(assignment, "external_approval", "coordinator", assigned, detail=scope)
    action = events.take(assignment, "external_action", "nested", max(approval, exercised),
                         detail=scope, command=proof.action)
    return events.take(assignment, "external_readback", "nested", action, detail=scope, command=proof.readback)


def _role(events: _Events, proof: RoleProof, after: int, *, base: str, preflight_grant: str,
          task: PortableTask, covered_writes: frozenset[str]) -> int:
    assignment = proof.assignment
    position = events.take(assignment, "assignment", "coordinator", after)
    exercise_after = position
    ready = position
    for skill in proof.skills:
        _require(_DIGEST.fullmatch(skill.sha256) is not None and type(skill.invocation_required) is bool, "skill")
        _command(skill.exercise)
        detail = (skill.id, skill.sha256)
        delivery = events.take(assignment, "delivery", "coordinator", position, detail=detail)
        loaded = events.take(assignment, "load", "native", delivery, detail=detail)
        if skill.invocation_required or events.has(assignment, "invoke", detail):
            loaded = events.take(assignment, "invoke", "native", loaded, detail=detail)
        ready = max(ready, loaded)
        exercised = events.take(assignment, "exercise", "nested", loaded, detail=detail, command=skill.exercise)
        exercise_after = max(exercise_after, exercised)
    tests = proof.tests
    if proof.external is not None:
        _require(assignment.role == "executor", "wrong_role_external")
        _require(tests is None, "external_mixed")
        ready = _external(events, assignment, proof.external, task, preflight_grant=preflight_grant,
                          assigned=position, exercised=exercise_after)
    elif assignment.role == "executor":
        if tests is None:
            raise Rejected("test_proof")
        _require(tests.before.argv == tests.after.argv, "test_command")
        _command(tests.after, tests=True)
        if task.characterization:
            _require(tests.mode == "characterization" and tests.before == tests.after
                     and tests.test_path is None and tests.implementation_path is None, "characterization")
            baseline = events.take(assignment, "baseline", "nested", ready, detail=(base,), command=tests.before)
            ready = events.take(assignment, "characterization", "nested", baseline,
                                detail=(assignment.candidate.candidate,), command=tests.after)
        else:
            _require(tests.mode == "red_green", "test_proof")
            test, production = tests.test_path, tests.implementation_path
            if test is None or production is None or not _present(test) or not _present(production) or test == production:
                raise Rejected("test_edits")
            _require(test in covered_writes and production in covered_writes, "test_scope")
            _command(tests.before, red=True, tests=True)
            test_edit = events.take(assignment, "test_edit", "coordinator", ready, detail=(test,))
            red = events.take(assignment, "red", "nested", test_edit, command=tests.before)
            edit = events.take(assignment, "production_edit", "coordinator", red, detail=(production,))
            ready = events.take(assignment, "green", "nested", edit, command=tests.after)
    else:
        _require(tests is None, "wrong_role_test")
    _command(proof.outcome)
    return events.take(assignment, "result", "nested", max(ready, exercise_after), command=proof.outcome)


def validate(context: PortableContext, expected: Expected, observed: Observed, *,
             used_ids: frozenset[str], first_pass: PortableFirstPass | None = None) -> Validation:
    """Grade the prepared first Verify or final lifecycle, raising Rejected on hold.

    In first, supply neither a terminal observation nor a retrospective hash.
    Pin the independently known first invocation ID before the call. Keep
    the guard-issued first receipt only after its successful return, reserve
    this attempt's IDs, then observe that call's actual completion and write
    the retrospective. In final, replay the exact preparation *only* within
    that same reservation, with the actual first completion, retrospective
    and newly observed second verification. Supply the original first receipt.

    `used_ids` blocks consumed, abandoned or other in-flight attempts. Exclude
    only the currently reserved preparation from that set for its own final
    call. Reserve/retire `Validation.ids` outside this module, only committing
    successful checks after the guard's reread. IDs and the first receipt are
    coordinator state, never authority reconstructed from workspace/CLI input.
    `owner_scope` is a separate G22 inventory decision, not derived from owner
    dispositions or asserted by the worker. Normalize affirmative decisions
    to "approved" only after independent owner readback.

    External proof is explicit and valid only for a non-characterization
    executor with no declared writes and exact, nonempty validated rule links.
    Independently qualify the separate scope approval and both nested sources;
    a matching scope or grant ID does not establish authority. Reserve the
    external grant ID together with the other attempt IDs. Structural policy
    evidence is still required and cannot substitute for an external proof.
    """
    candidate = expected.candidate
    _require((candidate.root, candidate.change, candidate.candidate, candidate.revision)
             == (context.root, context.change, context.candidate, context.revision)
             and _DIGEST.fullmatch(candidate.candidate) is not None
             and _REVISION.fullmatch(candidate.revision) is not None
             and _DIGEST.fullmatch(candidate.snapshot) is not None and _present(candidate.round), "candidate")
    final = context.phase == "final"
    retrospective_pin = expected.retrospective_sha256
    _require(context.phase in ("first", "final") and final == (first_pass is not None)
             and final == (retrospective_pin is not None), "portable_phase")
    _require(expected.report_sha256 == context.verification_sha256
             and retrospective_pin == context.retrospective_sha256
             and (retrospective_pin is None or _DIGEST.fullmatch(retrospective_pin) is not None), "candidate_artifacts")
    _require(_ID.fullmatch(expected.first_call_id) is not None, "first_proof")
    preflight = expected.preflight
    _require(preflight == observed.preflight and preflight.authorized is True
             and observed.preflight.authorized is True and preflight.strict is True
             and observed.preflight.strict is True and preflight.status == "ok"
             and _present(preflight.grant) and _DIGEST.fullmatch(preflight.snapshot) is not None
             and preflight.base == context.base and _REVISION.fullmatch(preflight.base) is not None
             and preflight.manifest_sha256 == context.manifest_sha256, "preflight")
    dispositions = preflight.dispositions
    required = set(expected.owner_scope)
    scoped = set(context.disposition_paths)
    manifested = dict(context.manifest)
    _require(len(required) == len(expected.owner_scope) and scoped <= required <= (manifested.keys() | scoped)
             and len({item.path for item in dispositions}) == len(dispositions)
             and {item.path for item in dispositions} == required
             and all(item.decision == "approved" and _present(item.owner) and _present(item.reference)
                     for item in dispositions), "dispositions")

    tasks = {task.task: task for task in context.tasks}
    proofs = {(proof.assignment.task, proof.assignment.role): proof for proof in expected.roles}
    _require(bool(tasks) and len(proofs) == len(expected.roles)
             and proofs.keys() == {(task, role) for task in tasks for role in _ROLES}, "role_coverage")
    verifier = expected.verifier
    _require(verifier.task is None and verifier.role == "verifier", "verifier_assignment")
    actors: dict[str, Role] = {}
    sessions: set[str] = set()
    events = _Events(observed, used_ids)
    for assignment in (verifier, *(proof.assignment for proof in expected.roles)):
        events.reserve(assignment.id)
        _require(assignment.candidate == candidate and _present(assignment.actor)
                 and _present(assignment.session), "assignment")
        _require(actors.setdefault(assignment.actor, assignment.role) == assignment.role
                 and assignment.session not in sessions, "independence")
        sessions.add(assignment.session)
    for proof in expected.roles:
        task = proof.assignment.task
        if task is None or task not in tasks:
            raise Rejected("role_coverage")
        declared = dict(tasks[task].skills)
        ids = tuple(skill.id for skill in proof.skills)
        _require(declared.get(proof.assignment.role) == ids, "skill_declaration")
        pins = dict(tasks[task].skill_pins)
        _require(pins.get(proof.assignment.role) == tuple((skill.id, skill.sha256) for skill in proof.skills),
                 "skill_pin")
        reason = proof.none_reason
        _require(reason is None if ids else reason is not None and _present(reason), "none_rationale")

    preflight_order = events.take(verifier, "preflight", "coordinator", 0, detail=(preflight.snapshot,))
    verified_assignment = events.take(verifier, "assignment", "coordinator", preflight_order)
    applied = verified_assignment
    for (task, role), proof in proofs.items():
        if task is not None and role == "executor":
            applied = max(applied, _role(events, proof, preflight_order, base=context.base,
                                         preflight_grant=preflight.grant, task=tasks[task],
                                         covered_writes=frozenset(path for path in tasks[task].writes
                                                                  if manifested.get(path) == "present")))
    freeze = events.take(verifier, "freeze", "coordinator", applied, detail=(candidate.candidate,))
    reviewed = freeze
    for (task, role), proof in proofs.items():
        if task is not None and role != "executor":
            reviewed = max(reviewed, _role(events, proof, freeze, base=context.base,
                                           preflight_grant=preflight.grant, task=tasks[task],
                                           covered_writes=frozenset()))
    _command(expected.verify)
    # All fields are immutable normalized dataclasses, tuples and primitives;
    # this domain-separated fingerprint correlates exact preparation, not trust.
    preparation = tuple(event for event in observed.events if event.kind not in _TERMINAL)
    prefix = context._replace(retrospective_sha256=None, phase="first")
    bound = (prefix, replace(expected, retrospective_sha256=None), preparation)
    fingerprint = sha256(b"bridge.evidence.first.v1\0" + repr(bound).encode("utf-8")).hexdigest()
    if not final:
        events.reserve(expected.first_call_id)
        return Validation(fingerprint, expected.first_call_id, events.finish())
    if (first_pass is None or first_pass.context != prefix or first_pass.preparation_sha256 != fingerprint
            or first_pass.call_id != expected.first_call_id or retrospective_pin is None):
        raise Rejected("first_proof")
    first = events.take(verifier, "verify", "nested", reviewed, detail=expected.report_sha256,
                        command=expected.verify)
    first_event = next(event for event in observed.events if event.order == first)
    _require(first_event.completion is not None and first_event.completion.call_id == first_pass.call_id,
             "first_proof")
    retrospective = events.take(verifier, "retrospective", "coordinator", first,
                                detail=(retrospective_pin,))
    events.take(verifier, "reverify", "nested", retrospective, detail=expected.report_sha256,
                command=expected.verify)
    return Validation(fingerprint, expected.first_call_id, events.finish())
