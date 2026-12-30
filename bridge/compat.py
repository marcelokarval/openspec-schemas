"""Verify a portable source set and project marked plans without host authority."""

from __future__ import annotations

import builtins
from collections.abc import Collection, Iterator, Mapping
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from types import ModuleType
from typing import Protocol, TypedDict, cast


_MANIFEST = "bridge/components.json"
_SELECTED = ("bridge/compat.py", "bridge/inventory.py")
_DAG = "superpowers-bridge/scripts/task_dag.py"
_SHA256 = re.compile(r"[0-9a-f]{64}")
_GIT_REV = re.compile(r"[0-9a-f]{40}")
_HOLD = re.compile(r"\[hold:([A-Za-z0-9_.:-]+)\]\s+\S.*")
_SKILL_ROLES = frozenset(("executor", "reviewer", "qa"))
_SKILL_ID = re.compile(r"global:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
_RULE_MARKER = "Bridge rule contract: 1"
_RULE_MARKER_PREFIX = re.compile(r"^ {0,3}Bridge[ \t]+rule[ \t]+contract[ \t]*:", re.I | re.ASCII)
_RULE_FIELD = re.compile(r"^ {0,3}(?:[-+*][ \t]+)?Rule[ \t]+(?:scenario|readiness)[ \t]*:", re.I | re.ASCII)
_RULE_BLOCKED = re.compile(r"Rule readiness:[ \t]*blocked[ \t]*")
_STATES = ("ready", "unknown", "checked", "blocked", "marked", "inconsistent")
_MAX_BYTES = 4 * 1024 * 1024


class ComponentIdentity(TypedDict):
    path: str
    sha256: str
    mode: str


class _Task(Protocol):
    fields: dict[str, list[str]]
    writes: tuple[str, ...]
    skills: dict[str, tuple[str, ...]]


_Plan = dict[str, _Task]
_Graph = tuple[list[str], dict[str, list[str]], dict[str, str]]


class _Front(Protocol):
    @property
    def held(self) -> tuple[str, ...]: ...
    @property
    def front(self) -> tuple[str, ...]: ...


class _Dag(Protocol):
    CHECKBOX: re.Pattern[str]
    PLAN_TASK: re.Pattern[str]
    SECTION: re.Pattern[str]

    def decode_artifact(self, data: bytes) -> str: ...

    def marked_contract(self, text: str) -> bool: ...

    def read_contract(self, plan_text: str, tasks_text: str) -> tuple[
        _Plan, dict[str, tuple[str, str]], _Graph,
    ]: ...

    def contract_lines(self, text: str, artifact: str) -> Iterator[tuple[int, str]]: ...

    def project_front(
        self, plan: _Plan, graph: _Graph, *, rule_blocked_tasks: Collection[str],
        decision_holds: Collection[str],
    ) -> _Front: ...


def _read_source(root: Path, logical: str) -> tuple[bytes, str]:
    # All logical paths are constants. Walk by descriptors so a symlink
    # cannot redirect a source read through a different directory.
    parts = logical.split("/")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        with ExitStack() as stack:
            parent = os.open(root, directory_flags)
            stack.callback(os.close, parent)
            for part in parts[:-1]:
                parent = os.open(part, directory_flags, dir_fd=parent)
                stack.callback(os.close, parent)
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            stack.callback(os.close, fd)
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > _MAX_BYTES:
                raise ValueError(f"cannot read regular source: {logical}")
            with os.fdopen(fd, "rb", closefd=False) as source:
                data = source.read(before.st_size + 1)
            after = os.fstat(fd)
    except OSError as error:
        raise ValueError(f"cannot read regular source: {logical}") from error
    if (len(data) != before.st_size or before.st_mode != after.st_mode
            or before.st_mtime_ns != after.st_mtime_ns or before.st_ctime_ns != after.st_ctime_ns):
        raise ValueError(f"source changed during read: {logical}")
    return data, "100755" if before.st_mode & stat.S_IXUSR else "100644"


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate manifest key")
    return result


def verify_components(root: Path, *, manifest_sha256: str) -> list[ComponentIdentity]:
    """Check selected standalone source bytes against an independently approved manifest pin."""
    raw, mode = _read_source(root, _MANIFEST)
    if sha256(raw).hexdigest() != manifest_sha256:
        raise ValueError("manifest digest mismatch")
    if mode != "100644":
        raise ValueError("manifest mode mismatch")
    try:
        document = cast(object, json.loads(raw, object_pairs_hook=_unique_object))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("invalid component manifest") from error
    if not isinstance(document, dict):
        raise ValueError("invalid component manifest")
    fields = cast(dict[str, object], document)
    version = fields.get("version")
    entries = fields.get("components")
    if type(version) is not int or version != 1 or not isinstance(entries, list):
        raise ValueError("invalid component manifest")
    expected: dict[str, ComponentIdentity] = {}
    for item in cast(list[object], entries):
        if not isinstance(item, dict):
            raise ValueError("invalid component entry")
        entry = cast(dict[str, object], item)
        path, digest, mode = entry.get("path"), entry.get("sha256"), entry.get("mode")
        if (entry.keys() != {"path", "sha256", "mode"} or not isinstance(path, str)
                or path not in _SELECTED or not isinstance(digest, str)
                or _SHA256.fullmatch(digest) is None or mode not in ("100644", "100755")):
            raise ValueError("invalid component entry")
        if path in expected:
            raise ValueError("duplicate component path")
        expected[path] = {"path": path, "sha256": digest, "mode": cast(str, mode)}
    if expected.keys() != set(_SELECTED):
        raise ValueError("incomplete component manifest")
    for path in _SELECTED:
        data, actual_mode = _read_source(root, path)
        if actual_mode != expected[path]["mode"]:
            raise ValueError(f"component mode mismatch: {path}")
        if sha256(data).hexdigest() != expected[path]["sha256"]:
            raise ValueError(f"component digest mismatch: {path}")
    return [expected[path] for path in _SELECTED]


def _validate_skill_declarations(assignments: Mapping[str, Mapping[str, tuple[str, ...]]]) -> None:
    """Check the portable declaration grammar, not local skill trust."""
    for task, by_role in assignments.items():
        if frozenset(by_role) != _SKILL_ROLES:
            raise ValueError(f"task {task}: expected executor, reviewer and qa")
        for role, keys in by_role.items():
            if len(keys) != len(set(keys)):
                raise ValueError(f"task {task}: skills {role}: duplicate reference")
            if any(_SKILL_ID.fullmatch(key) is None for key in keys):
                raise ValueError(f"task {task}: skills {role}: invalid origin or path")


def _load_dag(root: Path, approved_sha256: str) -> _Dag:
    data, mode = _read_source(root, _DAG)
    if mode != "100644" or sha256(data).hexdigest() != approved_sha256:
        raise ValueError(f"projection dependency digest mismatch: {_DAG}")
    # Execute the exact bytes verified above. Do not resolve imports by
    # adding a fixture directory to sys.path or reopening a bytecode cache.
    skill_declarations = ModuleType("skill_contract")
    vars(skill_declarations)["validate"] = _validate_skill_declarations

    def dag_import(
        name: str, globals_: Mapping[str, object] | None = None,
        locals_: Mapping[str, object] | None = None, fromlist: tuple[str, ...] = (), level: int = 0,
    ) -> ModuleType:
        if name == "skill_contract" and level == 0:
            return skill_declarations
        return cast(ModuleType, builtins.__import__(name, globals_, locals_, fromlist, level))

    # Bind the DAG's lazy skill import only in its private execution namespace.
    # The ambient module (if any), module search paths and builtins are untouched.
    module = ModuleType("_portable_bridge_dag")
    vars(module)["__builtins__"] = {**vars(builtins), "__import__": dag_import}
    name = f"{module.__name__}_{id(module)}"
    module.__name__ = name
    sys.modules[name] = module  # The DAG's dataclasses resolve their module during creation.
    try:
        exec(compile(data, _DAG, "exec"), vars(module))
    finally:
        del sys.modules[name]
    return cast(_Dag, module)


def _declared_rule_blocks(dag: _Dag, plan_text: str) -> set[str] | None:
    """Identify the rule marker and declared blocks without resolving external rules."""
    markers: list[str] = []
    fields = False
    task = None
    declared: set[str] = set()
    for _, line in dag.contract_lines(plan_text, "plan.md"):
        if _RULE_MARKER_PREFIX.match(line):
            markers.append(line)
        if match := dag.PLAN_TASK.fullmatch(line):
            task = match[1]
        elif dag.SECTION.match(line):
            task = None
        if _RULE_FIELD.match(line):
            fields = True
            if task is not None and _RULE_BLOCKED.fullmatch(line):
                declared.add(task)
    if (markers and markers != [_RULE_MARKER]) or (fields and not markers):
        raise ValueError("invalid rule contract marker")
    return declared if markers else None


def _bound_planning(
    observation: Mapping[str, object] | None, *, input_sha256: str, ids: list[str],
    states: Mapping[str, str], declared_blocks: set[str] | None, needs_skill_trust: bool,
) -> list[str]:
    if observation is None and declared_blocks is None and not needs_skill_trust:
        return []
    report = observation.get("rule_blocked_tasks") if observation is not None else None
    if (observation is None or observation.get("status") != "ok"
            or observation.get("input_sha256") != input_sha256 or not isinstance(report, list)):
        raise ValueError("projection requires a matching successful planning observation")
    blocked: set[str] = set()
    for task in cast(list[object], report):
        if (not isinstance(task, str) or task not in states or task in blocked
                or states[task] in {"checked", "inconsistent"}):
            raise ValueError("planning observation has invalid rule-blocked tasks")
        blocked.add(task)
    if blocked != (declared_blocks or set()):
        raise ValueError("planning observation has invalid rule-blocked tasks")
    return [task for task in ids if task in blocked]


def _bound_preflight(
    base: str | None, observation: Mapping[str, object] | None, *, input_sha256: str,
    blocked: list[str],
) -> dict[str, object]:
    if base is not None and _GIT_REV.fullmatch(base) and observation is not None:
        head, candidate = observation.get("head"), observation.get("candidate")
        if (observation.get("status") == "ok" and observation.get("base") == base
                and observation.get("strict") is True and observation.get("manifest") is True
                and observation.get("input_sha256") == input_sha256
                and observation.get("rule_blocked_tasks") == blocked
                and isinstance(head, str) and _GIT_REV.fullmatch(head)
                and isinstance(candidate, str) and _SHA256.fullmatch(candidate)):
            return {"status": "ok", "base": base, "head": head, "candidate": candidate,
                    "rule_blocked_tasks": blocked}
    raise ValueError("preflight requires a matching strict observation")


def project_legacy(
    root: Path, *, manifest_sha256: str, dag_sha256: str, plan_text: str, tasks_text: str,
    planning: Mapping[str, object] | None = None, preflight_base: str | None = None,
    preflight: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Project a marked plan, consuming but never granting trusted planning or preflight."""
    verify_components(root, manifest_sha256=manifest_sha256)
    dag = _load_dag(root, dag_sha256)
    # Structural readers share the DAG's normalization, but receipts bind the original inputs.
    input_sha256 = sha256(json.dumps([plan_text, tasks_text]).encode()).hexdigest()
    plan_source = dag.decode_artifact(plan_text.encode("utf-8"))
    tasks_source = dag.decode_artifact(tasks_text.encode("utf-8"))
    if not dag.marked_contract(plan_source):
        raise ValueError("marked task contract required")
    plan, _, graph = dag.read_contract(plan_source, tasks_source)
    ids, _, states = graph
    blocked = _bound_planning(
        planning, input_sha256=input_sha256, ids=ids, states=states,
        declared_blocks=_declared_rule_blocks(dag, plan_source),
        needs_skill_trust=any(keys for task in plan.values() for keys in task.skills.values()),
    )
    holds: dict[str, str] = {}
    for task in ids:
        stop = plan[task].fields["Stop"][0]
        if "[hold" in stop.lower():
            match = _HOLD.fullmatch(stop)
            if match is None or stop.lower().count("[hold") != 1:
                raise ValueError(f"invalid decision hold: {task}")
            holds[task] = match[1]
    projection = dag.project_front(plan, graph, rule_blocked_tasks=blocked, decision_holds=holds.keys())
    lines = {match[2]: number for number, line in dag.contract_lines(tasks_source, "tasks.md")
             if (match := dag.CHECKBOX.fullmatch(line.strip()))}
    if lines.keys() != states.keys():
        raise ValueError("checklist lines do not match the projected IDs")
    result: dict[str, object] = {
        "task_lines": lines, "planning": "structural_ok", "decision_holds": holds,
        "held": list(projection.held), "front": list(projection.front),
        "rule_blocked_tasks": blocked, "authorized": False, "verification": "not_checked",
    }
    result.update({state: [task for task in ids if states[task] == state] for state in _STATES})
    if any(plan[task].skills for task in ids):
        result["task_skills"] = {task: {role: list(skills) for role, skills in plan[task].skills.items()}
                                 for task in ids}
    if preflight_base is not None or preflight is not None:
        result["preflight"] = _bound_preflight(
            preflight_base, preflight, input_sha256=input_sha256, blocked=blocked)
        result["task_writes"] = {task: list(plan[task].writes) for task in ids}
    return result
