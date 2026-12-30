"""Qualify per-role model profiles from explicit inputs, without dispatching work."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from bridge.config import EffectiveConfig, Layer


type Role = Literal["executor", "reviewer", "qa"]
_ROLES: tuple[Role, Role, Role] = ("executor", "reviewer", "qa")
_ALLOWED = "policy.allowed_roles"
_LOCKS = "policy.locked_fields"
_OBSERVE = "evidence.observe_model"
_BIND = "evidence.bind_candidate"
_INDEPENDENT_EVIDENCE = "evidence.prohibit_self_attestation_only"
_INDEPENDENT_REVIEW = "models.profiles.review.independent"
_CHALLENGE_TRIGGER = "models.profiles.challenge.trigger"


@dataclass(frozen=True)
class ModelChoice:
    model: str
    reasoning: str


@dataclass(frozen=True)
class RoleRequirement:
    """An explicit constraint and its authority, separate from a preference."""

    source: str
    exact: ModelChoice | None = None
    minimum_reasoning: str | None = None


@dataclass(frozen=True)
class Capabilities:
    """Qualified role capabilities; reasoning order is lowest to highest."""

    available: tuple[ModelChoice, ...]
    reasoning_order: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class Session:
    session_id: str
    fresh: bool | None = None


@dataclass(frozen=True)
class Observation:
    """Runtime evidence supplied by the caller, never derived from capability."""

    choice: ModelChoice
    session_id: str
    candidate_id: str
    source: str
    independently_reported: bool


@dataclass(frozen=True)
class RoleContext:
    capabilities: Capabilities
    alternatives: tuple[ModelChoice, ...] = ()
    required: RoleRequirement | None = None
    session: Session | None = None
    observation: Observation | None = None


@dataclass(frozen=True)
class ConfigProvenance:
    field: str
    layers: tuple[Layer, ...]


@dataclass(frozen=True)
class RoutingIssue:
    code: str
    resume: str


@dataclass(frozen=True)
class RoleRouting:
    """An issue blocks qualification even if a selection or observation exists."""

    role: Role
    profile: str
    recommended: ModelChoice | None
    required: RoleRequirement | None
    resolved: ModelChoice | None
    observed: ModelChoice | None  # None means unknown, never the requested profile.
    independent: bool | None
    locked_preference: bool
    fallback_reason: str | None
    issue: RoutingIssue | None
    config_provenance: tuple[ConfigProvenance, ...]
    capability_source: str | None
    observation_source: str | None


@dataclass(frozen=True)
class Challenge:
    recommended: ModelChoice
    provenance: ConfigProvenance


@dataclass(frozen=True)
class ProfileRouting:
    task_id: str
    roles: tuple[RoleRouting, ...]
    challenge: Challenge | None


def _preference(config: EffectiveConfig, field: str) -> ModelChoice | None:
    value = config.get(field)
    if isinstance(value, str):
        model, _, reasoning = value.partition("#")
        if model and reasoning:
            return ModelChoice(model, reasoning)
    return None


def _meets_floor(choice: ModelChoice, floor: str, order: tuple[str, ...]) -> bool:
    return (
        len(set(order)) == len(order) and floor in order and choice.reasoning in order
        and order.index(choice.reasoning) >= order.index(floor)
    )


def _select(
    context: RoleContext, preferred: ModelChoice, exact: ModelChoice | None, floor: str | None,
) -> tuple[ModelChoice | None, str | None, RoutingIssue | None]:
    available = context.capabilities.available
    if exact is not None:
        if exact not in available:
            return None, None, RoutingIssue(
                "required-profile-unavailable", "Provide the exact profile or obtain a revised human constraint.",
            )
        candidates = (exact,)
    else:
        candidates = tuple(choice for choice in (preferred, *context.alternatives) if choice in available)
        if not candidates:
            issue = RoutingIssue(
                "unapproved-substitution", "Provide the preferred profile or an explicitly allowed equivalent.",
            ) if available else RoutingIssue("profile-unavailable", "Provide a qualified role capability.")
            return None, None, issue

    selected = next((
        choice for choice in candidates
        if floor is None or _meets_floor(choice, floor, context.capabilities.reasoning_order)
    ), None)
    if selected is None:
        return None, None, RoutingIssue(
            "reasoning-floor-not-met", "Provide a profile proven to meet the floor or obtain a revised human floor.",
        )
    if selected == preferred:
        return selected, None, None
    if exact is not None:
        return selected, "exact-profile-required", None
    return selected, "preferred-below-floor" if preferred in available else "preferred-unavailable", None


def _observation(
    config: EffectiveConfig, context: RoleContext | None, candidate_id: str | None,
) -> Observation | None:
    if context is None or context.observation is None or context.session is None:
        return None
    report = context.observation
    if not (context.session.session_id.strip() and report.session_id == context.session.session_id):
        return None
    if config.get(_BIND) is True and not (
        candidate_id and candidate_id.strip() and candidate_id == report.candidate_id
    ):
        return None
    if config.get(_INDEPENDENT_EVIDENCE) is True and report.independently_reported is not True:
        return None
    if not (report.source.strip() and report.choice.model.strip() and report.choice.reasoning.strip()):
        return None
    return report


def _review_independence(
    session: Session | None, author: str | None, executor: str | None,
) -> bool | None:
    if session is None or not session.session_id.strip():
        return None
    if session.session_id in (author, executor) or session.fresh is False:
        return False
    if author is None or not author.strip():
        return None
    return session.fresh


def _resolve_role(
    config: EffectiveConfig, role: Role, profile: str, context: RoleContext | None,
    author_session: str | None, executor_session: str | None, candidate_id: str | None,
) -> RoleRouting:
    field = f"models.profiles.{profile}.preferred"
    preferred = _preference(config, field)
    locks = config.get(_LOCKS)
    locked = isinstance(locks, tuple) and any(
        isinstance(lock, str) and (field == lock or field.startswith(lock + ".")) for lock in locks
    )
    required = context.required if context else None
    exact = required.exact if required else None
    floor = required.minimum_reasoning if required else None
    independent = None
    if role == "reviewer":
        independent = _review_independence(context.session if context else None, author_session, executor_session)
    report = _observation(config, context, candidate_id)
    allowed = config.get(_ALLOWED)

    resolved = None
    fallback = None
    if not isinstance(allowed, tuple) or role not in allowed:
        issue = RoutingIssue("role-not-allowed", "Obtain a human-approved policy that allows this role.")
    elif preferred is None:
        issue = RoutingIssue("unknown-profile", "Declare an effective preference for this task profile key.")
    elif role == "reviewer" and independent is not True:
        issue = RoutingIssue(
            "review-not-independent",
            "Identify the author session and provide a fresh reviewer session distinct from the author and executor sessions.",
        )
    elif context is None:
        issue = RoutingIssue("role-context-missing", "Supply qualified capability evidence for this role.")
    elif locked and exact is not None and exact != preferred:
        issue = RoutingIssue("locked-profile-conflict", "Reconcile the exact profile with the human lock.")
    else:
        resolved, fallback, issue = _select(context, preferred, preferred if locked else exact, floor)
        if issue is None and report is None and config.get(_OBSERVE) == "required":
            issue = RoutingIssue(
                "observation-required", "Supply independent model/reasoning observation for this session and candidate.",
            )
        elif issue is None and report is not None and report.choice != resolved:
            issue = RoutingIssue(
                "observation-conflicts-with-resolution", "Reconcile the observed profile with the resolved binding.",
            )

    fields = (field, _ALLOWED, _OBSERVE, _BIND, _INDEPENDENT_EVIDENCE)
    if role == "reviewer":
        fields += (_INDEPENDENT_REVIEW,)
    if locked:
        fields += (_LOCKS,)
    return RoleRouting(
        role=role, profile=profile, recommended=preferred, required=required, resolved=resolved,
        observed=report.choice if report else None, independent=independent, locked_preference=locked,
        fallback_reason=fallback, issue=issue,
        config_provenance=tuple(ConfigProvenance(key, config.provenance.get(key, ())) for key in fields),
        capability_source=context.capabilities.source if context else None,
        observation_source=report.source if report else None,
    )


def resolve_profiles(
    config: EffectiveConfig, task_id: str, profiles: Sequence[str], *,
    roles: Mapping[Role, RoleContext], author_session: str | None = None,
    candidate_id: str | None = None, material_uncertainty: bool = False,
) -> ProfileRouting:
    """Resolve validated task profile keys in executor, reviewer, QA order.

    The caller supplies trusted constraints and observations; this function
    neither checks host authority nor changes the session or the plan.
    """
    if len(profiles) != len(_ROLES):
        raise ValueError("Profiles requires ordered executor, reviewer and QA keys.")
    challenge = None
    if material_uncertainty and config.get(_CHALLENGE_TRIGGER) == "material_uncertainty":
        field = "models.profiles.challenge.preferred"
        preferred = _preference(config, field)
        if preferred is not None:
            challenge = Challenge(preferred, ConfigProvenance(field, config.provenance.get(field, ())))
    executor = roles.get("executor")
    executor_session = executor.session.session_id if executor is not None and executor.session is not None else None
    return ProfileRouting(task_id, tuple(
        _resolve_role(config, role, profile, roles.get(role), author_session, executor_session, candidate_id)
        for role, profile in zip(_ROLES, profiles, strict=True)
    ), challenge)
