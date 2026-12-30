"""Correlate normalized installation and planning observations without I/O."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePath, PurePosixPath, PureWindowsPath
import re

from bridge.cli import JSONObject, JSONValue, OperationError, Outcome, Request
from bridge.planning import (
    BundleReference, ManagedBinding, ManagedDiscovery, ManagedHandoff, NativeStatus,
    PlanIdentity, ValidationObservation, Validator, qualify_managed_handoff,
)

_LAYERS = ("explicit", "change", "project", "engine")
_SOURCES = ("project", "user", "package")
_SHA256 = re.compile(r"[a-f0-9]{64}")
_PIN = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_COVERAGE = ("planned", "complete", "incomplete", "indeterminate", "unknown")
_CHECKS = ("pass", "fail", "unknown")
_NATIVE_HANDOFF_ONLY = {"native_listing", "native_status", "apply_requires", "artifacts", "strict_validation"}


def _error(field: str, instruction: str) -> OperationError:
    return OperationError("invalid_input", field, instruction)


def _bounded(raw: JSONValue, depth: int = 0, remaining: int = 32768) -> int:
    if depth > 8 or (isinstance(raw, str) and len(raw) > 1024):
        raise _error("inputs", "Supply normalized observations, not raw command output.")
    if isinstance(raw, (dict, list)):
        if len(raw) > 512:
            raise _error("inputs", "Limit each evidence object or list to 512 entries.")
        if isinstance(raw, dict):
            for key, value in raw.items():
                if len(key) > 128:
                    raise _error("inputs", "Use only bounded observation field names.")
                remaining = _bounded(value, depth + 1, remaining - len(key))
        else:
            for value in raw:
                remaining = _bounded(value, depth + 1, remaining)
    remaining -= len(raw) if isinstance(raw, str) else 1
    if remaining < 0:
        raise _error("inputs", "Supply at most 32,768 characters and evidence nodes in total.")
    return remaining


def _text(value: JSONValue, field: str, pattern: re.Pattern[str] | None = None) -> str:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or any(not char.isprintable() for char in value) or (pattern is not None and not pattern.fullmatch(value))
    ):
        raise _error(field, "Supply a normalized single-line observation.")
    return value


def _path(value: str, field: str) -> PurePath:
    path = PureWindowsPath(value) if PureWindowsPath(value).drive and not value.startswith("/") else PurePosixPath(value)
    if not path.is_absolute() or ".." in path.parts or str(path) != value:
        raise _error(field, "Supply an absolute normalized path from discovery.")
    return path


@dataclass(frozen=True)
class _Observation:
    data: JSONObject
    field: str

    def fields(self, *names: str) -> None:
        if self.data.keys() - set(names):
            raise OperationError("unknown_field", self.field, "Use only documented doctor observation fields.")

    def child(self, name: str, *, optional: bool = False) -> _Observation:
        value = self.data.get(name)
        field = f"{self.field}.{name}"
        if value is None and optional:
            return _Observation({}, field)
        if not isinstance(value, dict):
            raise _error(field, "Supply the normalized observation object.")
        return _Observation(value, field)

    def text(self, name: str, pattern: re.Pattern[str] | None = None) -> str:
        return _text(self.data.get(name), f"{self.field}.{name}", pattern)

    def path(self, name: str) -> str:
        value = self.text(name)
        return str(_path(value, f"{self.field}.{name}"))

    def choice(self, name: str, *choices: str) -> str:
        value = self.text(name)
        if value not in choices:
            raise _error(f"{self.field}.{name}", f"Use one of: {', '.join(choices)}.")
        return value

    def flag(self, name: str, *, optional: bool = False) -> bool:
        value = self.data.get(name)
        if optional and value is None:
            return False
        if not isinstance(value, bool):
            raise _error(f"{self.field}.{name}", "Supply a JSON boolean observation.")
        return value

    def strings(self, name: str, *, paths: bool = False) -> tuple[str, ...]:
        items = self.data.get(name)
        field = f"{self.field}.{name}"
        if not isinstance(items, list):
            raise _error(field, "Supply a JSON array of observations.")
        values = tuple(_text(item, field) for item in items)
        return tuple(str(_path(value, field)) for value in values) if paths else values


def _selection(
    obs: _Observation, issues: list[str], *, change: str | None, change_bound: bool,
) -> tuple[str | None, str | None]:
    for layer in _LAYERS:
        if layer == "change" and change is None:
            continue
        if layer not in obs.data:
            issues.append(f"collect.{layer}")
            return None, None
        if obs.data[layer] is not None:
            if layer == "change" and not change_bound:
                return None, None
            return layer, obs.text(layer, _NAME)
    issues.append("collect.engine")
    return None, None


def _schema_target(path: PurePath, name: str | None) -> bool:
    expected = path.parent if name is None else path.parent.parent / name
    return path == expected / "schema.yaml"


def _project_source_matches(source: str, path: PurePath, name: str | None, root: PurePath | None) -> bool:
    bundle_name = path.parent.name if name is None else name
    in_project_slot = root is not None and path == root / "openspec" / "schemas" / bundle_name / "schema.yaml"
    return (source == "project") == in_project_slot


def _resolved(obs: _Observation, issues: list[str]) -> tuple[str, PurePath, str]:
    name = obs.text("name", _NAME)
    path = _path(obs.text("path"), f"{obs.field}.path")
    if not _schema_target(path, name):
        issues.append(f"{obs.field.rsplit('.', 1)[-1]}.path")
    return name, path, obs.text("sha256", _SHA256)


def _schema_source(
    obs: _Observation, project_root: PurePath | None, name: str | None, which: tuple[str, PurePath, str] | None,
    native_source: str | None, issues: list[str],
) -> tuple[str | None, list[JSONValue]]:
    items = obs.data.get("candidates")
    if items is None:
        issues.append("collect.candidates")
        return native_source, []
    if not isinstance(items, list):
        raise _error(f"{obs.field}.candidates", "Supply the inspected source/path observations as an array.")
    candidates: list[tuple[str, PurePath]] = []
    for item in items:
        if not isinstance(item, dict):
            raise _error(f"{obs.field}.candidates", "Supply an object per inspected source.")
        candidate = _Observation(item, f"{obs.field}.candidates")
        candidate.fields("source", "path")
        source = candidate.choice("source", *_SOURCES)
        path = _path(candidate.text("path"), f"{candidate.field}.path")
        if not _schema_target(path, name):
            issues.append("candidates.path")
        if "project_root" in obs.data and not _project_source_matches(source, path, name, project_root):
            issues.append("candidates.project")
        candidates.append((source, path))
    if len({source for source, _ in candidates}) != len(candidates):
        issues.append("candidates.duplicate_source")
    if len({path for _, path in candidates}) != len(candidates):
        issues.append("candidates.duplicate_path")
    candidates.sort(key=lambda pair: (_SOURCES.index(pair[0]), str(pair[1])))
    if which is None:
        return None, []
    if not candidates or candidates[0][1] != which[1]:
        issues.append("candidates.which")
    if candidates and native_source is not None and candidates[0][0] != native_source:
        issues.append("which.source")
    return native_source, [str(path) for _, path in candidates if path != which[1]]


def _installation(obs: _Observation, change: str | None) -> JSONObject:
    obs.fields("project_root", *_LAYERS, "status", "which", "validate", "candidates", "cli_version", "bundle")
    issues: list[str] = []
    root = None if obs.data.get("project_root") is None else obs.path("project_root")
    root_path = _path(root, obs.field) if root is not None else None
    if "project_root" not in obs.data:
        issues.append("collect.project_root")
    elif root is None and (obs.data.get("project") is not None or obs.data.get("change") is not None):
        issues.append("project_root")

    status = obs.child("status", optional=True)
    status.fields("schemaName", "changeRoot")
    change_root: str | None = None
    status_name: str | None = None
    wrong_change_binding = False
    if status.data:
        status_name = status.text("schemaName", _NAME)
        change_root = status.path("changeRoot")
        change_path = _path(change_root, status.field)
        wrong_change_binding = (
            ("project_root" in obs.data and root_path is None)
            or (root_path is not None and (change_path == root_path or not change_path.is_relative_to(root_path)))
            or change is None or change_path.name != change
        )
        if wrong_change_binding:
            issues.append("status.changeRoot")
    elif root is not None and change is not None:
        issues.append("collect.status")
    change_bound = change_root is not None and root_path is not None and not wrong_change_binding
    if obs.data.get("change") is not None:
        obs.text("change", _NAME)
        if change is None or wrong_change_binding or ("project_root" in obs.data and root_path is None):
            issues.append("change.unbound")
        elif not change_bound:
            issues.append("collect.change.binding")
    selection_source, name = _selection(obs, issues, change=change, change_bound=change_bound)
    if name is not None and status_name is not None and status_name != name:
        issues.append("status.schemaName")

    which_obs = obs.child("which", optional=True)
    which_obs.fields("name", "path", "sha256", "source")
    which = _resolved(which_obs, issues) if which_obs.data else None
    native_source = None
    if which is None:
        issues.append("collect.which")
    else:
        if name is not None and which[0] != name:
            issues.append("which.name")
        if status_name is not None and status_name != which[0]:
            issues.append("status.schemaName")
        if which_obs.data.get("source") is None:
            issues.append("collect.which.source")
        else:
            native_source = which_obs.choice("source", *_SOURCES)
            if "project_root" in obs.data and not _project_source_matches(native_source, which[1], which[0], root_path):
                issues.append("which.project")

    target_name = name if name is not None else which[0] if which is not None else None
    source, shadowed = _schema_source(obs, root_path, target_name, which, native_source, issues)
    validation = obs.child("validate", optional=True)
    validation.fields("name", "path", "sha256", "passed")
    passed: bool | None = None
    validated = None
    if validation.data:
        validated = _resolved(validation, issues)
        if (which is not None and validated != which) or (target_name is not None and validated[0] != target_name):
            issues.append("validate.identity")
        passed = validation.flag("passed")
    else:
        issues.append("collect.validate")

    bundle = obs.child("bundle", optional=True)
    bundle.fields("name", "path", "sha256", "version", "schema_version", "pin", "review_pins")
    bundle_version = schema_version = bundle_pin = None
    review_pins: JSONObject | None = None
    if obs.data.get("bundle") is not None:
        bundle_identity = _resolved(bundle, issues)
        observed_version = bundle.text("version", _NAME)
        observed_schema_version = bundle.text("schema_version", _NAME)
        observed_pin = bundle.text("pin", _PIN)
        pins = bundle.child("review_pins")
        pins.fields("openspec", "superpowers")
        observed_pins: JSONObject = {key: pins.text(key, _NAME) for key in ("openspec", "superpowers")}
        if (
            bundle_identity[0] != "superpowers-bridge"
            or (which is not None and bundle_identity != which)
            or (validated is not None and bundle_identity != validated)
        ):
            issues.append("bundle.identity")
        elif which is not None and _schema_target(bundle_identity[1], bundle_identity[0]):
            bundle_version, schema_version, bundle_pin = observed_version, observed_schema_version, observed_pin
            review_pins = observed_pins
    elif which is not None and which[0] == "superpowers-bridge":
        issues.append("collect.bundle")
    schema_result = (
        "mismatch" if any(not issue.startswith("collect.") for issue in issues) else
        "unknown" if any(issue != "collect.bundle" for issue in issues) else "pass" if passed else "fail"
    )
    cli_version = None if obs.data.get("cli_version") is None else obs.text("cli_version", _NAME)
    if cli_version is None:
        issues.append("collect.cli_version")
    return {
        "project": "present" if root else "absent" if "project_root" in obs.data else "unknown",
        "project_root": root, "change_root": change_root, "selection_source": selection_source, "schema_name": name,
        "status_schema_name": status_name,
        "schema_path": str(which[1]) if which is not None else None, "schema_source": source, "shadowed_paths": shadowed,
        "schema_validation": schema_result, "bundle_version": bundle_version, "schema_version": schema_version,
        "bundle_pin": bundle_pin, "review_pins": review_pins, "cli_version": cli_version,
        "issues": list(dict.fromkeys(issues)),
    }


def _binding(obs: _Observation) -> ManagedBinding:
    obs.fields("root", "change_id", "change_path", "schema", "schema_origin", "bundle_path", "bundle_version",
               "schema_version", "bundle_pin", "owner", "output_paths", "task_index")
    return ManagedBinding(
        obs.path("root"), obs.text("change_id"), obs.path("change_path"), obs.text("schema", _NAME),
        obs.choice("schema_origin", *_SOURCES), obs.path("bundle_path"), obs.text("bundle_version", _NAME),
        obs.text("schema_version", _NAME), obs.text("bundle_pin", _PIN), obs.text("owner"),
        obs.strings("output_paths", paths=True), obs.path("task_index"),
    )


def _discovery(obs: _Observation) -> ManagedDiscovery:
    obs.fields("binding", "editable_indexes", "observation_id", "reference")
    reference = obs.child("reference", optional=True)
    reference.fields("path", "version", "schema_version", "pin")
    return ManagedDiscovery(
        _binding(obs.child("binding")), obs.strings("editable_indexes", paths=True), obs.text("observation_id", _NAME),
        BundleReference(reference.path("path"), reference.text("version", _NAME), reference.text("schema_version", _NAME),
                        reference.text("pin", _PIN)) if reference.data else None,
    )


def _plan(obs: _Observation) -> PlanIdentity:
    obs.fields("input_sha256", "snapshot", "change_id", "rules", "holds")
    return PlanIdentity(
        obs.text("input_sha256", _SHA256), obs.text("snapshot", _SHA256), obs.text("change_id", _NAME),
        obs.strings("rules"), obs.strings("holds"),
    )


def _validator(obs: _Observation) -> ValidationObservation | None:
    if not obs.data:
        return None
    obs.fields("binding", "input_sha256", "passed", "validator", "strict", "marked", "require_skills", "require_coverage")
    validator: Validator = (
        "openspec-validate" if obs.choice("validator", "openspec-validate", "bridge-planning") == "openspec-validate"
        else "bridge-planning"
    )
    return ValidationObservation(
        _binding(obs.child("binding")), obs.text("input_sha256", _SHA256), obs.flag("passed"), validator,
        obs.flag("strict", optional=True), obs.flag("marked", optional=True), obs.flag("require_skills", optional=True),
        obs.flag("require_coverage", optional=True),
    )


def _native(obs: _Observation) -> NativeStatus | None:
    if not obs.data:
        return None
    obs.fields("apply_requires", "artifacts", "is_planning_complete", "root", "change_path", "schema")
    artifacts = obs.child("artifacts")
    return NativeStatus(
        obs.strings("apply_requires"),
        tuple((_text(key, artifacts.field, _NAME), artifacts.text(key, _NAME)) for key in artifacts.data),
        obs.flag("is_planning_complete"), obs.path("root"), obs.path("change_path"), obs.text("schema", _NAME),
    )


def _structure(
    obs: _Observation, snapshot: str | None, result: JSONObject, issues: list[str], *,
    plan: PlanIdentity | None = None, receipt_bound: bool = True,
) -> None:
    obs.fields("input_sha256", "current_input_sha256", "task_source", "snapshot", "task", "skill", "rule",
               "coverage", "marked", "require_skills", "require_coverage")
    checks: JSONObject = {
        key: obs.choice(key, *_CHECKS, *extra) if obs.data.get(key) is not None else "unknown"
        for key, extra in (("task", ()), ("skill", ()), ("rule", ("not-applicable",)))
    }
    coverage = obs.choice("coverage", *_COVERAGE) if obs.data.get("coverage") is not None else "unknown"
    observed = obs.text("snapshot", _SHA256) if obs.data.get("snapshot") is not None else None
    digest = obs.text("input_sha256", _SHA256) if obs.data.get("input_sha256") is not None else None
    current = obs.text("current_input_sha256", _SHA256) if obs.data.get("current_input_sha256") is not None else None
    task_source = obs.path("task_source") if obs.data.get("task_source") is not None else None
    canonical = result["task_source"]
    flags = all([obs.flag(flag, optional=True) for flag in ("marked", "require_skills", "require_coverage")])
    missing = None in (snapshot, observed, digest, current, task_source, canonical)
    if missing:
        issues.append("collect.structure.identity")
    stale = [
        field for field, first, second in (
            ("snapshot", observed, snapshot), ("snapshot", observed, plan.snapshot if plan is not None else None),
            ("snapshot", snapshot, plan.snapshot if plan is not None else None),
            ("input_sha256", digest, current), ("input_sha256", digest, plan.input_sha256 if plan is not None else None),
            ("input_sha256", current, plan.input_sha256 if plan is not None else None),
            ("task_source", task_source, canonical),
        ) if first is not None and second is not None and first != second
    ]
    issues.extend(f"structure.{field}" for field in stale)
    rule_required = plan is not None and bool(plan.rules) and checks["rule"] != "pass"
    if rule_required:
        issues.append("structure.rule")
    if coverage == "complete":
        issues.append("structure.coverage")
    if not flags or "unknown" in checks.values() or coverage == "unknown":
        issues.append("collect.structure.checks")

    if stale:
        outcome = "stale"
    elif "fail" in checks.values() or (rule_required and checks["rule"] == "not-applicable") or coverage == "complete":
        issues.append("structure.checks")
        outcome = "fail"
    elif missing or not receipt_bound or not flags or "unknown" in checks.values() or rule_required:
        outcome = "unknown"
    else:
        outcome = "pass" if coverage == "planned" else "unknown"
    if outcome != "pass" and coverage in ("planned", "complete"):
        coverage = "unknown"
    result.update(structural=outcome, checks=checks, coverage=coverage, planning_snapshot=observed)


def _artifacts(
    obs: _Observation, result: JSONObject, issues: list[str], *, binding: ManagedBinding | None = None,
    discovered: tuple[str, ...] = (),
) -> bool:
    obs.fields("owner", "task_source", "editable_sources")
    if binding is None:
        owner = None if obs.data.get("owner") is None else obs.text("owner")
        task_source = None if obs.data.get("task_source") is None else obs.path("task_source")
        sources = () if obs.data.get("editable_sources") is None else obs.strings("editable_sources", paths=True)
    else:
        owner, task_source, sources = binding.owner, binding.task_index, discovered
        if obs.data:
            issues.append("artifacts.managed_source")
    if not owner:
        issues.append("collect.artifacts.owner")
    if task_source is None or task_source not in sources:
        issues.append("collect.artifacts.task_source")
    competing: list[JSONValue] = [path for path in sorted(set(sources) - {task_source})]
    if competing or len(set(sources)) != len(sources):
        issues.append("artifacts.competing_sources")
    result.update(owner=owner, task_source=task_source, competing_sources=competing)
    return bool(owner) and task_source is not None and sources == (task_source,) and (binding is None or not obs.data)


def _managed(
    request: Request, obs: _Observation, structure: _Observation, artifacts: _Observation,
    installation: JSONObject, result: JSONObject, issues: list[str],
) -> None:
    obs.fields("before", "after", "listed_change_ids", "native", "plan", "fresh_read", "strict", "bridge")
    result["integration"] = "blocked"
    if not obs.data:
        issues.append("collect.managed")
        _artifacts(artifacts, result, issues)
        _structure(structure, request.snapshot, result, issues, receipt_bound=False)
        return
    before = _discovery(obs.child("before"))
    after = _discovery(obs.child("after"))
    plan = _plan(obs.child("plan"))
    fresh = obs.child("fresh_read", optional=True)
    native = _native(obs.child("native", optional=True))
    handoff = ManagedHandoff(
        after, obs.strings("listed_change_ids"), native, plan, _validator(obs.child("strict", optional=True)),
        _validator(obs.child("bridge", optional=True)), _plan(fresh) if fresh.data else None,
    )
    checked = qualify_managed_handoff(before, handoff)
    issues.extend(checked.issues)
    binding = after.binding
    source_bound = _artifacts(
        artifacts, result, issues, binding=binding,
        discovered=tuple(dict.fromkeys(before.editable_indexes + after.editable_indexes)),
    )
    if request.change is None:
        issues.append("collect.managed.change")
    elif request.change != binding.change_id:
        issues.append("managed.change")
    if request.snapshot is not None and request.snapshot != plan.snapshot:
        issues.append("managed.snapshot")
    # Shared handoff diagnostics also cover native prerequisites. Those can
    # block integration without invalidating an otherwise bound Bridge receipt.
    receipt_bound = source_bound and request.change == binding.change_id and all(
        issue.partition(".")[0] in _NATIVE_HANDOFF_ONLY for issue in checked.issues
    )
    _structure(structure, request.snapshot, result, issues, plan=plan, receipt_bound=receipt_bound)
    if native is not None:
        result["native_status"] = {
            "root": native.root, "changeRoot": native.change_path, "schemaName": native.schema,
            "isPlanningComplete": native.is_planning_complete,
        }
        result["native_artifacts"] = {key: status for key, status in native.artifacts}
    result["bundle_pin"] = binding.bundle_pin
    result["managed_binding"] = {
        "root": binding.root, "change_id": binding.change_id, "change_path": binding.change_path,
        "output_paths": list(binding.output_paths), "schema": binding.schema, "schema_origin": binding.schema_origin,
        "bundle_path": binding.bundle_path, "bundle_version": binding.bundle_version, "schema_version": binding.schema_version,
    }
    if result["structural"] != "pass":
        issues.append("structure")
    for field, expected in (
        ("project_root", binding.root), ("change_root", binding.change_path), ("schema_name", binding.schema),
        ("schema_source", binding.schema_origin), ("bundle_version", binding.bundle_version),
        ("schema_version", binding.schema_version), ("bundle_pin", binding.bundle_pin),
    ):
        if installation[field] is None and not (field == "project_root" and installation["project"] == "absent"):
            issues.append(f"collect.installation.{field}")
        elif installation[field] != expected:
            issues.append(f"installation.{field}")
    schema_path = installation["schema_path"]
    if not isinstance(schema_path, str):
        issues.append("collect.installation.schema_path")
    elif _path(schema_path, "installation.schema_path") != (
        _path(binding.bundle_path, "managed.binding.bundle_path") / "schema.yaml"
    ):
        issues.append("installation.schema_path")
    if installation["schema_validation"] != "pass" or installation["issues"]:
        issues.append("installation")
    if not issues:
        result["integration"] = "integrated-planning"


def handle_doctor(request: Request) -> Outcome:
    """Diagnose observation consistency; never collect evidence or attest authority."""
    _bounded(request.inputs)
    inputs = _Observation(request.inputs, "inputs")
    inputs.fields("mode", "installation", "artifacts", "structure", "managed")
    mode = inputs.choice("mode", "standalone", "import", "openspec-managed")
    installation = _installation(inputs.child("installation", optional=True), request.change)
    structure = inputs.child("structure", optional=True)
    artifacts = inputs.child("artifacts", optional=True)
    managed = inputs.child("managed", optional=True)
    issues: list[str] = []
    result: JSONObject = {
        "mode": mode, "installation": installation, "adapter_qualification": "not-assessed", "native_status": None,
        "native_artifacts": None,
        "bundle_pin": installation["bundle_pin"], "managed_binding": None, "evidence": "normalized-observations",
    }
    if mode == "openspec-managed":
        _managed(request, managed, structure, artifacts, installation, result, issues)
    else:
        if managed.data:
            raise _error("inputs.managed", "Supply managed evidence only for openspec-managed diagnosis.")
        source_bound = _artifacts(artifacts, result, issues)
        _structure(structure, request.snapshot, result, issues, receipt_bound=source_bound)
        result["integration"] = "unavailable" if mode == "standalone" else "pending"
        issues.append("native_handoff" if mode == "standalone" else "import.revalidated_destination")
    result["issues"] = list(dict.fromkeys(issues))
    return Outcome("bridge.doctor", result)
