"""Qualify explicit role skill requirements without loading or granting use."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import json
import re
from typing import Literal, cast

from bridge.catalog import Catalog
from bridge.config import EffectiveConfig
from bridge.registry import LibraryBinding, RegistryArtifacts, validate_destination
from bridge.routing import ProfileRouting, Role, RoleRouting

type Phase = Literal[
    "discovery", "brainstorm", "architecture", "specification", "planning",
    "planning-review", "implementation", "review", "qa", "verification",
]
type DiscoveryKind = Literal[
    "optional-aid", "required-service", "missing-required-skill", "new-write-path", "scope-change",
]
type SkillKind = Literal["required", "optional", "emergent"]
type _FailureStatus = Literal["missing", "unavailable", "disallowed"]
type SkillStatus = Literal["qualified"] | _FailureStatus

_PHASES: tuple[Phase, ...] = (
    "discovery", "brainstorm", "architecture", "specification", "planning",
    "planning-review", "implementation", "review", "qa", "verification",
)
_MAX_CLOSURE = 256
# Match catalog.schema.json #/$defs/skillId even when no catalog call is allowed.
_SKILL_ID = re.compile(r"[a-z][a-z0-9-]{0,63}:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
_MAX_SKILL_ID_LENGTH = 512


@dataclass(frozen=True)
class RoleSkills:
    outcome: str
    required: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()
    none_reason: str | None = None


@dataclass(frozen=True)
class DestinationTrust:
    """Keep the reviewed artifact pair independent from the destination."""

    binding: LibraryBinding
    deployed: RegistryArtifacts
    trusted: RegistryArtifacts


@dataclass(frozen=True)
class HostContext:
    """Destination facts; tools are available and in scope, budget is remaining."""

    tools: frozenset[str]
    capabilities: frozenset[str]
    token_budget: int
    destination: DestinationTrust | None = None


@dataclass(frozen=True)
class Discovery:
    role: Role
    kind: DiscoveryKind
    subject: str


@dataclass(frozen=True)
class QualifiedSkill:
    skill_id: str
    revision: str
    skill_sha256: str
    resources: tuple[tuple[str, str], ...]
    dependencies: tuple[str, ...]
    tools: tuple[str, ...]
    host_requirements: tuple[str, ...]
    estimated_tokens: int


@dataclass(frozen=True)
class SkillDecision:
    kind: SkillKind
    skill_id: str
    status: SkillStatus
    reason: str | None = None
    blocked_on: str | None = None
    closure: tuple[QualifiedSkill, ...] = ()


@dataclass(frozen=True)
class SelectionIssue:
    code: str
    role: Role | None
    subject: str | None
    resume: str


@dataclass(frozen=True)
class RoleSelection:
    role: Role
    outcome: str
    none_reason: str | None
    required_closure: tuple[QualifiedSkill, ...]
    decisions: tuple[SkillDecision, ...]
    estimated_tokens: int
    token_budget: int | None


@dataclass(frozen=True)
class Selection:
    task_id: str
    phase: Phase
    roles: tuple[RoleSelection, ...]
    issues: tuple[SelectionIssue, ...]
    execution_authorized: Literal[False] = field(default=False, init=False)

    @property
    def ready(self) -> bool:
        return not self.issues


@dataclass(frozen=True)
class _Failure:
    status: _FailureStatus
    reason: str
    skill_id: str


def _destination_failure(error: ValueError, skill_id: str) -> _Failure:
    # The v1 verifier has structured reason prefixes, but no public error type.
    reason = str(error).split(": ", 1)[-1].partition(" ")[0]
    if reason in ("unregistered-skill", "missing-root", "missing-document", "missing-resource"):
        return _Failure("missing", reason, skill_id)
    if reason in ("unreadable-root", "unreadable-document", "unreadable-resource"):
        return _Failure("unavailable", reason, skill_id)
    if reason in (
        "role-unavailable", "revision-mismatch", "indirect-root", "indirect-document",
        "indirect-resource", "document-drift", "resource-drift", "tsv-differs-from-reviewed",
        "manifest-differs-from-reviewed",
    ):
        return _Failure("disallowed", reason, skill_id)
    return _Failure("disallowed", "destination-rejected", skill_id)


def _reviewed_pins(trusted: RegistryArtifacts, skill_id: str) -> tuple[str, dict[str, str]]:
    # Called only after 2.2 validates both artifact formats and the requested row.
    digest = next(
        pin for row in trusted.tsv.decode("utf-8").splitlines()
        for key, pin, _ in (row.split("\t"),) if key == skill_id
    )
    manifest = cast(dict[str, object], json.loads(trusted.manifest))
    resources = cast(dict[str, dict[str, str]], manifest["resources"])
    return digest, resources[skill_id]


def _check_skill(
    config: EffectiveConfig, catalog: Catalog, phase: Phase, role: Role, host: HostContext, skill_id: str,
) -> QualifiedSkill | _Failure:
    origin = skill_id.partition(":")[0]
    sources = config.get("skills.sources")
    if not isinstance(sources, tuple) or not any(
        isinstance(source, Mapping) and source.get("id") == origin for source in sources
    ):
        return _Failure("disallowed", "origin-ineligible", skill_id)
    # 2.1 can discover other origins; 2.2 currently verifies only global pins.
    if origin != "global":
        return _Failure("disallowed", "origin-without-destination-verifier", skill_id)
    detail = catalog.detail(skill_id)
    if detail.status == "ineligible":
        return _Failure("disallowed", detail.reason or "catalog-ineligible", skill_id)
    if detail.reason == "not-found":
        return _Failure("missing", "not-found", skill_id)
    if detail.reason == "qualified-id-required":
        return _Failure("disallowed", "qualified-id-required", skill_id)
    data = detail.metadata
    if detail.status != "available" or data is None or detail.revision is None:
        return _Failure("unavailable", detail.reason or "metadata-unavailable", skill_id)
    pins, cost, dependencies, tools, requirements = (
        data["pins"], data["cost"], data["dependencies"], data["tools"], data["host_compatibility"],
    )
    if pins is None or cost is None or dependencies is None or tools is None or requirements is None:
        return _Failure("unavailable", "metadata-unavailable", skill_id)
    if phase not in (data["phases"] or ()):
        return _Failure("disallowed", "phase-not-applicable", skill_id)
    if role not in (data["roles"] or ()):
        return _Failure("disallowed", "catalog-role-ineligible", skill_id)
    destination = host.destination
    if destination is None:
        return _Failure("unavailable", "destination-trust-unavailable", skill_id)
    if detail.revision != destination.binding.revision:
        return _Failure("disallowed", "catalog-destination-revision-mismatch", skill_id)
    try:
        validate_destination(
            destination.binding, destination.deployed, trusted=destination.trusted,
            skill_id=skill_id, role=role,
        )
    except ValueError as error:
        return _destination_failure(error, skill_id)
    except OSError:
        return _Failure("unavailable", "destination-unreadable", skill_id)
    digest, resources = _reviewed_pins(destination.trusted, skill_id)
    if digest != pins["skill_sha256"] or resources != pins["resources"]:
        return _Failure("disallowed", "catalog-reviewed-pins-mismatch", skill_id)
    if not host.tools.issuperset(tools):
        return _Failure("unavailable", "tools-unavailable", skill_id)
    if not host.capabilities.issuperset(requirements):
        return _Failure("disallowed", "host-incompatible", skill_id)
    return QualifiedSkill(
        skill_id, detail.revision, digest, tuple(sorted(resources.items())), tuple(dependencies),
        tuple(tools), tuple(requirements), cost,
    )


def _dependency_closure(
    skill_id: str, *, known: dict[str, QualifiedSkill | _Failure],
    config: EffectiveConfig, catalog: Catalog, phase: Phase, role: Role, host: HostContext,
) -> tuple[QualifiedSkill, ...] | _Failure:
    """Return unique, dependency-first skills; never pass a partial closure."""
    ordered: dict[str, QualifiedSkill] = {}
    visiting: set[str] = set()
    pending = [(skill_id, False)]
    while pending:
        key, done = pending.pop()
        if key in ordered:
            continue
        if not done and key in visiting:
            return _Failure("disallowed", "dependency-cycle", key)
        if not done and len(ordered) + len(visiting) >= _MAX_CLOSURE:
            return _Failure("unavailable", "dependency-limit", key)
        if key not in known:
            known[key] = _check_skill(config, catalog, phase, role, host, key)
        skill = known[key]
        if isinstance(skill, _Failure):
            return skill
        if done:
            visiting.remove(key)
            ordered[key] = skill
        else:
            visiting.add(key)
            pending.append((key, True))
            pending.extend((dependency, False) for dependency in reversed(skill.dependencies))
    return tuple(ordered.values())


def _valid_skill_id(skill_id: str) -> bool:
    return len(skill_id) <= _MAX_SKILL_ID_LENGTH and _SKILL_ID.fullmatch(skill_id) is not None


def _role_issue(
    config: EffectiveConfig, role: Role, declaration: RoleSkills,
    route: RoleRouting | None, host: HostContext | None,
) -> SelectionIssue | None:
    for kind, keys in (("required", declaration.required), ("optional", declaration.optional)):
        for index, key in enumerate(keys):
            if not _valid_skill_id(key):
                return SelectionIssue(
                    "invalid-declared-skill-id", role, f"{kind}[{index}]", "declare-canonical-skill-id",
                )
    allowed = config.get("policy.allowed_roles")
    if not isinstance(allowed, tuple) or role not in allowed:
        return SelectionIssue("role-not-allowed", role, None, "reconcile-role-policy")
    if route is None:
        return SelectionIssue("role-routing-missing", role, None, "qualify-role-routing")
    if route.issue is not None:
        return SelectionIssue(route.issue.code, role, None, route.issue.resume)
    if route.resolved is None or (role == "reviewer" and route.independent is not True):
        return SelectionIssue("role-routing-unqualified", role, None, "qualify-role-routing")
    if not declaration.outcome.strip():
        return SelectionIssue("role-outcome-required", role, None, "declare-role-outcome")
    choices = (*declaration.required, *declaration.optional)
    if choices and declaration.none_reason is not None:
        return SelectionIssue("none-conflicts-with-skills", role, None, "correct-role-declaration")
    if len(set(choices)) != len(choices):
        return SelectionIssue("duplicate-skill-declaration", role, None, "correct-role-declaration")
    if not choices:
        if config.get("skills.selection.allow_none") is not True:
            return SelectionIssue("none-disallowed", role, None, "correct-role-declaration")
        if not declaration.none_reason or not declaration.none_reason.strip():
            return SelectionIssue("none-rationale-required", role, None, "justify-none")
    if host is None or type(host.token_budget) is not int or host.token_budget < 0:
        return SelectionIssue("host-budget-unavailable", role, None, "qualify-destination-host")
    return None


def _qualify_role(
    config: EffectiveConfig, catalog: Catalog, phase: Phase, role: Role,
    declaration: RoleSkills, host: HostContext, emergent: tuple[str, ...],
) -> RoleSelection:
    requests: list[tuple[SkillKind, str]] = [
        *(("required", key) for key in declaration.required),
        *(("optional", key) for key in declaration.optional),
        *(("emergent", key) for key in emergent),
    ]
    decisions: list[SkillDecision] = []
    required: dict[str, QualifiedSkill] = {}
    accepted: set[str] = set()
    known: dict[str, QualifiedSkill | _Failure] = {}
    cost = 0
    for kind, key in requests:
        if kind == "emergent" and config.get("skills.selection.allow_emergent_discovery") is not True:
            decisions.append(SkillDecision(kind, key, "disallowed", "emergent-discovery-denied"))
            continue
        if kind != "required" and config.get("skills.context.resolve_on_demand") is not True:
            decisions.append(SkillDecision(kind, key, "disallowed", "on-demand-resolution-denied"))
            continue
        closure = _dependency_closure(
            key, known=known, config=config, catalog=catalog, phase=phase, role=role, host=host,
        )
        if isinstance(closure, _Failure):
            decisions.append(SkillDecision(kind, key, closure.status, closure.reason, closure.skill_id))
            continue
        incremental = sum(skill.estimated_tokens for skill in closure if skill.skill_id not in accepted)
        if cost + incremental > host.token_budget:
            decisions.append(SkillDecision(kind, key, "unavailable", "context-budget-exceeded", key))
            continue
        cost += incremental
        accepted.update(skill.skill_id for skill in closure)
        if kind == "required":
            required.update((skill.skill_id, skill) for skill in closure)
        decisions.append(SkillDecision(kind, key, "qualified", closure=closure))
    return RoleSelection(
        role, declaration.outcome, declaration.none_reason, tuple(required.values()),
        tuple(decisions), cost, host.token_budget,
    )


def qualify_selection(
    config: EffectiveConfig, catalog: Catalog, *, phase: Phase, routing: ProfileRouting,
    requested_roles: tuple[Role, ...], declarations: Mapping[Role, RoleSkills],
    hosts: Mapping[Role, HostContext], discoveries: tuple[Discovery, ...] = (),
) -> Selection:
    """Evaluate only declared roles and explicit discoveries for one task/phase.

    The caller binds these inputs to the same current task and destination
    facts. A ready result is handoff evidence, not authority to use a skill.
    """
    if phase not in _PHASES:
        raise ValueError("unknown-selection-phase")
    issues: list[SelectionIssue] = []
    roles: list[RoleSelection] = []
    routes = {route.role: route for route in routing.roles}
    requested = tuple(dict.fromkeys(requested_roles))
    if not requested or len(requested) != len(requested_roles):
        issues.append(SelectionIssue("invalid-requested-roles", None, None, "declare-requested-roles"))
    for role in sorted(declarations.keys() - set(requested)):
        issues.append(SelectionIssue("role-not-requested", role, None, "reconcile-role-scope"))

    emergent: dict[Role, list[str]] = {}
    for discovery in discoveries:
        role, kind, subject = discovery.role, discovery.kind, discovery.subject
        if role not in requested:
            issues.append(SelectionIssue("invalid-discovery", role, None, "reconcile-role-scope"))
        elif kind == "optional-aid":
            if _valid_skill_id(subject):
                emergent.setdefault(role, []).append(subject)
            else:
                issues.append(SelectionIssue("invalid-discovery-skill-id", role, kind, "report-canonical-skill-id"))
        elif not subject.strip():
            issues.append(SelectionIssue("invalid-discovery", role, None, "reconcile-role-scope"))
        else:
            resume = "qualify-equivalent-or-replan" if kind == "missing-required-skill" else "replan-and-revalidate"
            issues.append(SelectionIssue(kind, role, subject, resume))

    for role in requested:
        declaration = declarations.get(role)
        if declaration is None:
            issues.append(SelectionIssue("role-declaration-missing", role, None, "declare-role-outcome-and-skills"))
            continue
        host = hosts.get(role)
        issue = _role_issue(config, role, declaration, routes.get(role), host)
        if issue is not None:
            issues.append(issue)
            roles.append(RoleSelection(role, declaration.outcome, declaration.none_reason, (), (), 0, None))
            continue
        assert host is not None
        result = _qualify_role(
            config, catalog, phase, role, declaration, host, tuple(dict.fromkeys(emergent.get(role, ()))),
        )
        for decision in result.decisions:
            if decision.kind == "required" and decision.status != "qualified":
                issues.append(SelectionIssue(
                    "required-skill-unqualified", role, decision.skill_id, "qualify-equivalent-or-replan",
                ))
        roles.append(result)
    return Selection(routing.task_id, phase, tuple(roles), tuple(issues))
