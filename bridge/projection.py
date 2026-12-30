"""Derive a bounded role view from normalized, read-only v1 records.

The host must acquire and verify canonical records independently of the caller
before using a packet in a real workflow. The CLI accepts the same records for
structural rehearsal; a self-consistent digest is not proof of their origin,
that they are current on disk, or that anyone is allowed to act. No submitted
path, reference, tool name or proof command is opened, imported or executed.
"""

from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import TYPE_CHECKING, NoReturn

from bridge.cli import JSONObject, JSONValue, OperationError, Outcome, Request

if TYPE_CHECKING:
    import task_dag as _dag
else:
    def _packaged_dag() -> ModuleType:
        """Load the reviewed 1.3 primitive, not a namespace from the caller's sys.path."""
        path = Path(__file__).resolve().parents[1] / "superpowers-bridge/scripts/task_dag.py"
        try:
            source = path.read_bytes()
        except OSError as exc:
            raise ImportError("Packaged task graph is unavailable.") from exc
        if sha256(source).hexdigest() != "27b6c5fb39b80f96d4b5f7915f90f296762efa3f236224b04bfe2c0f546c4b92":
            raise ImportError("Packaged task graph does not match the reviewed 1.3 source.")
        # Dataclasses need a module entry during initialization; no cache
        # can substitute different bytes or cause filesystem writes.
        module = ModuleType("_bridge_packet_dag")
        sys.modules[module.__name__] = module
        try:
            exec(compile(source, str(path), "exec"), vars(module))
        finally:
            del sys.modules[module.__name__]
        return module

    _dag = _packaged_dag()


_DOMAIN = b"bridge.project.canonical.v1\0"
_ROLES = ("executor", "reviewer", "qa")
_TASK_ID = re.compile(r"[0-9]+\.[0-9]+")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_REFERENCE = re.compile(r"[A-Za-z0-9_.:@+-]{1,128}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
# Match 2.3 and catalog.schema.json without invoking selection or catalog code.
_SKILL_ID = re.compile(r"[a-z][a-z0-9-]{0,63}:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
_MAX_SKILL_ID_LENGTH = 512
_MAX_REFERENCES = 16
_MAX_PACKET_BYTES = 1024 * 1024
_MAX_CANONICAL_BYTES = 4 * 1024 * 1024


def _encode(value: JSONValue) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def snapshot_id(canonical: JSONObject) -> str:
    """Compute a v1 snapshot ID; not validation, attestation or freshness proof."""
    return sha256(_DOMAIN + _encode(canonical)).hexdigest()


def _invalid(field: str, message: str = "Supply a complete normalized projection record.") -> NoReturn:
    raise OperationError("invalid_input", field, message)


def _blocked(field: str, message: str) -> NoReturn:
    raise OperationError("policy_blocked", field, message)


def _object(value: JSONValue, field: str, required: str | None = None, *,
            optional: str = "") -> JSONObject:
    if not isinstance(value, dict):
        _invalid(field, "Supply a JSON object.")
    if required is not None:
        keys = set(required.split())
        if value.keys() - keys - set(optional.split()):
            raise OperationError("unknown_field", field, "Remove fields outside the projection contract.")
        if keys - value.keys():
            missing = min(keys - value.keys())
            raise OperationError("missing_input", f"{field}.{missing}", "Supply the required projection field.")
    return value


def _matches(pattern: re.Pattern[str], value: str) -> bool:
    return pattern.fullmatch(value) is not None


def _text(value: JSONValue, field: str, valid: Callable[[str], object] = _dag.prose) -> str:
    if not isinstance(value, str) or not valid(value) or any(
        ord(char) < 32 or ord(char) == 127 or 0xD800 <= ord(char) <= 0xDFFF for char in value
    ):
        _invalid(field, "Supply a concrete literal fitting the projection field.")
    return value


def _identifier(value: JSONValue, field: str) -> str:
    return _text(value, field, _IDENTIFIER.fullmatch)


def _digest(value: JSONValue, field: str) -> str:
    return _text(value, field, _SHA256.fullmatch)


def _strings(value: JSONValue, field: str, valid: Callable[[str], object]) -> tuple[str, ...]:
    if not isinstance(value, list):
        _invalid(field, "Supply a JSON array of distinct literals.")
    values = tuple(_text(item, field, valid) for item in value)
    if len(set(values)) != len(values):
        _invalid(field, "Remove duplicate literals.")
    return values


def _reference(value: JSONValue, field: str, artifacts: JSONObject) -> str:
    def valid(reference: str) -> bool:
        path, separator, anchor = reference.partition("#")
        return path in artifacts and (not separator or _matches(_REFERENCE, anchor))

    return _text(value, field, valid)


def _identity(identity: JSONValue, field: str) -> tuple[str, str]:
    data = _object(identity, field, "actor session")
    return _identifier(data["actor"], f"{field}.actor"), _identifier(data["session"], f"{field}.session")


def _valid_skill_id(skill_id: str) -> bool:
    return len(skill_id) <= _MAX_SKILL_ID_LENGTH and _matches(_SKILL_ID, skill_id)


def _assignment(assignment: JSONValue, field: str) -> tuple[str, str]:
    role = _object(assignment, field, "actor session profile outcome none_reason skills optional_skills tools proof_commands")
    identity = _identity({k: role[k] for k in ("actor", "session")}, field)
    profile = _object(role["profile"], f"{field}.profile", "key resolution model")
    _identifier(profile["key"], f"{field}.profile.key")
    if profile["resolution"] == "unknown":
        if profile["model"] is not None:
            _invalid(f"{field}.profile", "An unknown model must be null.")
    elif profile["resolution"] in ("preferred", "fallback"):
        _text(profile["model"], f"{field}.profile.model",
              re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/+-]*(?:#[A-Za-z0-9_.-]+)?").fullmatch)
    else:
        _invalid(f"{field}.profile.resolution", "Use preferred, fallback, or unknown.")
    _text(role["outcome"], f"{field}.outcome", str.strip)
    required = _strings(role["skills"], f"{field}.skills", _valid_skill_id)
    optional = _strings(role["optional_skills"], f"{field}.optional_skills", _valid_skill_id)
    if set(required).intersection(optional):
        _invalid(f"{field}.optional_skills", "Do not declare the same skill as both required and optional.")
    if required or optional:
        if role["none_reason"] is not None:
            _invalid(f"{field}.none_reason", "A none rationale conflicts with declared skills.")
    else:
        _text(role["none_reason"], f"{field}.none_reason", str.strip)
    _strings(role["tools"], f"{field}.tools", _dag.token)
    proof = role["proof_commands"]
    if not isinstance(proof, list) or not proof:
        _invalid(f"{field}.proof_commands", "Supply at least one literal argv reference.")
    for command in proof:
        if not isinstance(command, list) or not command:
            _invalid(f"{field}.proof_commands", "Supply nonempty argv arrays, not shell source.")
        for argument in command:
            _text(argument, f"{field}.proof_commands", str.strip)
    return identity


def _traces(value: JSONValue, field: str, artifacts: JSONObject) -> bool:
    if not isinstance(value, list) or not value:
        _invalid(field, "Supply the requirement, decision and relevant scenarios.")
    seen: set[tuple[str, str]] = set()
    pending = False
    for entry in value:
        trace = _object(entry, field, "requirement requirement_reference decision decision_reference "
                                      "decision_text rule status scenarios")
        requirement = _text(trace["requirement"], f"{field}.requirement",
                            re.compile(r"(?:REQ|DELTA)-[A-Za-z0-9][A-Za-z0-9_-]{0,95}").fullmatch)
        decision = _text(trace["decision"], f"{field}.decision",
                         re.compile(r"DEC-[A-Za-z0-9][A-Za-z0-9_-]{0,95}").fullmatch)
        if (requirement, decision) in seen:
            _invalid(field, "Trace each requirement and decision pair once.")
        seen.add((requirement, decision))
        for key in ("requirement_reference", "decision_reference"):
            _reference(trace[key], f"{field}.{key}", artifacts)
        _text(trace["decision_text"], f"{field}.decision_text")
        if trace["status"] not in ("approved", "proposed", "blocked"):
            _invalid(f"{field}.status", "Use approved, proposed, or blocked.")
        pending |= trace["status"] != "approved"
        rule = trace["rule"]
        if rule is not None:
            _text(rule, f"{field}.rule", re.compile(r"BR-[A-Za-z0-9][A-Za-z0-9_-]{0,95}").fullmatch)
        scenarios = trace["scenarios"]
        if not isinstance(scenarios, list) or (rule is not None and not scenarios):
            _invalid(f"{field}.scenarios", "Supply all linked scenarios for the material rule.")
        ids: set[str] = set()
        for candidate in scenarios:
            scenario = _object(candidate, f"{field}.scenarios", "id when then")
            identifier = _identifier(scenario["id"], f"{field}.scenarios.id")
            if identifier in ids:
                _invalid(f"{field}.scenarios", "Use each linked scenario ID once per trace.")
            ids.add(identifier)
            for key in ("when", "then"):
                _text(scenario[key], f"{field}.scenarios.{key}")
    return pending


def _capture(canonical: JSONObject) -> tuple[JSONObject, _dag.TaskPlan, _dag.Graph, set[str], set[str]]:
    artifacts = _object(canonical["artifacts"], "inputs.canonical.artifacts")
    if not {"plan.md", "tasks.md"} <= artifacts.keys():
        _invalid("inputs.canonical.artifacts", "Bind the canonical plan and progress index.")
    for path, artifact in artifacts.items():
        _text(path, "inputs.canonical.artifacts", _dag.exact_path)
        details = _object(artifact, "inputs.canonical.artifacts", "mode sha256")
        _digest(details["sha256"], "inputs.canonical.artifacts.sha256")
        if details["mode"] not in ("100644", "100755"):
            _invalid("inputs.canonical.artifacts.mode", "Use a regular file mode.")
    pins = _object(canonical["source_pins"], "inputs.canonical.source_pins")
    if not pins:
        _invalid("inputs.canonical.source_pins", "Bind the normalized source pins.")
    for name, digest in pins.items():
        _identifier(name, "inputs.canonical.source_pins")
        _digest(digest, "inputs.canonical.source_pins")

    tasks_field = "inputs.canonical.tasks"
    tasks = _object(canonical["tasks"], tasks_field)
    plan: _dag.TaskPlan = {}
    boxes: _dag.Checkboxes = {}
    pending: set[str] = set()
    for task_id, entry in tasks.items():
        _text(task_id, tasks_field, _TASK_ID.fullmatch)
        task = _object(entry, tasks_field, "mark depends needs produces outcome writes exclusions resources "
                                         "stop resume author roles traces references")
        mark = task["mark"]
        if not isinstance(mark, str) or mark not in (" ", "x", "~"):
            _invalid(f"{tasks_field}.mark", "Use a normalized checkbox mark: space, x, or ~.")
        parents = _strings(task["depends"], f"{tasks_field}.depends", _TASK_ID.fullmatch)
        needs = {producer: _text(output, f"{tasks_field}.needs", _dag.token)
                 for producer, output in _object(task["needs"], f"{tasks_field}.needs").items()}
        if needs.keys() != set(parents):
            _invalid(f"{tasks_field}.needs", "Match exactly one output to each literal dependency.")
        writes = _strings(task["writes"], f"{tasks_field}.writes", _dag.exact_path)
        exclusions = _strings(task["exclusions"], f"{tasks_field}.exclusions", _dag.exact_path)
        if any(w == e or w.startswith(e + "/") or e.startswith(w + "/") for w in writes for e in exclusions):
            _invalid(f"{tasks_field}.exclusions", "Keep write paths and exclusions disjoint.")
        output = _text(task["produces"], f"{tasks_field}.produces", _dag.token)
        resources = _strings(task["resources"], f"{tasks_field}.resources", _dag.token)
        outcome = _text(task["outcome"], f"{tasks_field}.outcome")
        for key in ("stop", "resume"):
            _text(task[key], f"{tasks_field}.{key}")
        author = _identity(task["author"], f"{tasks_field}.author")
        roles = _object(task["roles"], f"{tasks_field}.roles", "executor reviewer qa")
        assignments = {role: _assignment(roles[role], f"{tasks_field}.roles.{role}") for role in _ROLES}
        reviewer = assignments["reviewer"]
        executor = assignments["executor"]
        if any(reviewer[i] in (author[i], executor[i]) for i in range(2)):
            pending.add(task_id)
        if _traces(task["traces"], f"{tasks_field}.traces", artifacts):
            pending.add(task_id)
        references = _strings(task["references"], f"{tasks_field}.references", str.strip)
        if not 1 <= len(references) <= _MAX_REFERENCES:
            _invalid(f"{tasks_field}.references", "Supply 1–16 pinned deeper references.")
        for reference in references:
            _reference(reference, f"{tasks_field}.references", artifacts)
        plan[task_id] = _dag.PlannedTask(
            outcome, parents=parents, output=output, needs=needs, writes=writes, resources=resources,
        )
        boxes[task_id] = (mark, outcome)
    try:
        graph = _dag.derive_graph(plan, boxes)
    except _dag.ContractError:
        _invalid(tasks_field, "Resolve missing dependencies or cycles in the canonical task graph.")
    for task in plan.values():
        if any(plan[parent].output != output for parent, output in task.needs.items()):
            _invalid(f"{tasks_field}.needs", "Bind each need to its dependency's exact declared output.")

    hold_sets: list[set[str]] = []
    for key in ("rule_holds", "decision_holds"):
        field = f"inputs.canonical.{key}"
        holds = _object(canonical[key], field)
        if holds.keys() - tasks.keys():
            _invalid(field, "Resolve holds to existing literal task IDs.")
        for reason in holds.values():
            _text(reason, field)
        hold_sets.append(set(holds))
    return tasks, plan, graph, hold_sets[0], hold_sets[1] | pending


def _accepted(canonical: JSONObject, plan: _dag.TaskPlan, states: _dag.States) -> dict[str, JSONObject]:
    field = "inputs.canonical.accepted_outputs"
    outputs = _object(canonical["accepted_outputs"], field)
    artifacts = _object(canonical["artifacts"], "inputs.canonical.artifacts")
    accepted: dict[str, JSONObject] = {}
    for task, raw in outputs.items():
        evidence = _object(raw, field, "output sha256 reference")
        if states.get(task) != "checked" or evidence["output"] != plan[task].output:
            _invalid(field, "Bind accepted evidence to a consistently checked task's exact output.")
        digest = _digest(evidence["sha256"], f"{field}.sha256")
        reference = _reference(evidence["reference"], f"{field}.reference", artifacts)
        artifact = _object(artifacts[reference.partition("#")[0]], field)
        if digest != artifact["sha256"]:
            _invalid(f"{field}.sha256", "Match the pinned output artifact.")
        accepted[task] = {"task": task, **evidence}
    return accepted


def handle_project(request: Request) -> Outcome:
    """Generate a packet, or validate `inputs.packet` by exact regeneration.

    Hosts use the same handler with dispatch, supplying frozen normalized JSON
    under `inputs.canonical` and an independently captured snapshot ID. Compare
    stored packets to fresh records, not to the records shipped with the packet.
    Each role supplies the external selection's `outcome` and `none_reason`,
    with explicit `skills` (required IDs) and `optional_skills` (optional IDs).
    These are declarations, not observations of skill qualification or use.
    The compact ASCII JSON of the whole packet (not its envelope) must fit.
    """
    if request.operation != "project":
        _invalid("operation", "Use project for a role packet.")
    task_id, role = request.task, request.role
    if task_id is None or role is None or request.snapshot is None:
        raise OperationError("missing_input", "task/role/snapshot", "Bind the literal task, role and snapshot.")
    inputs = _object(request.inputs, "inputs", "canonical budget_bytes", optional="packet")
    canonical = _object(inputs["canonical"], "inputs.canonical", "version change scope repository location "
                        "artifact_owner artifact_mode artifacts source_pins tasks rule_holds decision_holds accepted_outputs")
    encoded = _encode(canonical)
    if len(encoded) > _MAX_CANONICAL_BYTES:
        _invalid("inputs.canonical", "Use normalized records within 4 MiB.")
    current = sha256(_DOMAIN + encoded).hexdigest()
    if current != request.snapshot or canonical["change"] != request.change or canonical["scope"] != request.scope:
        raise OperationError("stale_snapshot", "snapshot", "Recompute the snapshot from the current canonical bindings.")
    if type(canonical["version"]) is not int or canonical["version"] != 1:
        _invalid("inputs.canonical.version", "Use the JSON integer 1.")
    for key in ("change", "scope", "repository", "artifact_owner"):
        _identifier(canonical[key], f"inputs.canonical.{key}")
    _text(canonical["location"], "inputs.canonical.location", _dag.exact_path)
    mode = canonical["artifact_mode"]
    if mode == "import":
        _blocked("inputs.canonical.artifact_mode", "Resolve the import to one canonical editable source first.")
    if mode not in ("openspec-managed", "standalone"):
        _invalid("inputs.canonical.artifact_mode", "Use openspec-managed, standalone, or import.")
    budget = inputs["budget_bytes"]
    if type(budget) is not int or not 1 <= budget <= _MAX_PACKET_BYTES:
        _invalid("inputs.budget_bytes", "Use an integer packet byte budget from 1 through 1048576.")
    prior = _object(inputs["packet"], "inputs.packet") if "packet" in inputs else None
    if prior is not None and prior.get("snapshot") != current:
        raise OperationError("stale_snapshot", "inputs.packet.snapshot", "Regenerate against the current snapshot.")
    tasks, plan, graph, rule_holds, decision_holds = _capture(canonical)
    if task_id not in plan:
        _invalid("task", "Select an exact task ID from the canonical graph.")
    ids, _, states = graph
    accepted = _accepted(canonical, plan, states)
    # Withheld evidence on a checked edge is a hold, not a reservation.
    # The DAG propagates the hold while retaining any existing marked claims.
    evidence_holds = {
        consumer for consumer, task in plan.items()
        if any(states[parent] == "checked" and parent not in accepted for parent in task.needs)
    }
    projection = _dag.project_front(
        plan, graph, rule_blocked_tasks=rule_holds, decision_holds=decision_holds | evidence_holds,
    )
    if task_id in projection.held:
        if task_id in evidence_holds:
            _blocked("inputs.canonical.accepted_outputs", "Bind accepted evidence for each exact Needs edge.")
        _blocked("task", "Resolve rule, decision, review or accepted-output holds on the task or its prerequisites.")
    if task_id not in projection.dependency_ready:
        _blocked("task", "Select a dependency-ready pending task in the current graph.")
    if task_id not in projection.front:
        _blocked("task", "Wait for the overlapping write or resource claim to clear and refresh the front.")

    task = _object(tasks[task_id], "inputs.canonical.tasks")
    needed = plan[task_id].needs
    upstream: list[JSONValue] = [accepted[parent] for parent in ids if parent in needed]
    assignment = _object(_object(task["roles"], "roles")[role], "role")
    packet: JSONObject = {
        "version": 1, "change": request.change, "scope": request.scope,
        "task": task_id, "role": role, "snapshot": current,
        "qualification": "structural_only", "execution_authorized": False,
        "outcome": task["outcome"], "produces": task["produces"], "traces": task["traces"],
        "upstream": upstream, "exclusions": task["exclusions"],
        "writes": task["writes"] if role == "executor" else [], "resources": task["resources"],
        "profile": assignment["profile"], "role_outcome": assignment["outcome"],
        "none_reason": assignment["none_reason"], "skills": assignment["skills"],
        "optional_skills": assignment["optional_skills"], "tools": assignment["tools"],
        "proof_commands": assignment["proof_commands"], "stop": task["stop"], "resume": task["resume"],
        "references": task["references"],
    }
    packet_bytes = _encode(packet)
    if len(packet_bytes) > budget:
        raise OperationError("budget_exceeded", "inputs.budget_bytes",
                             f"Use at least {len(packet_bytes)} bytes or resize the canonical task contract.")
    if prior is not None and _encode(prior) != packet_bytes:
        _invalid("inputs.packet", "Regenerate the packet for this exact task and role; do not edit derived context.")
    return Outcome(provenance="bridge.projection", data={"qualification": "structural_only"}, packet=packet)
