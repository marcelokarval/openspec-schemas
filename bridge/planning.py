"""Portable planning predicates over observations supplied by a trusted caller.

The host discovers and normalizes paths, obtains validation and review evidence,
and interprets the user's mandate. This module does none of those operations,
does not attest the origin of supplied observations and never grants authority.
"""

from dataclasses import dataclass, fields
from pathlib import PurePath, PurePosixPath, PureWindowsPath
import re
from typing import Literal, cast


type Route = Literal['ANSWER', 'ANALYZE', 'DIRECT', 'FOCUSED', 'FULL', 'RESUME', 'REVALIDATE']
type Operation = Literal['CREATE', 'CONTINUE', 'UPDATE', 'ANALYZE', 'REVALIDATE']
type IntentKind = Literal['question', 'diagnosis', 'editorial', 'change']
type Work = Literal['read-only', 'editorial-only', 'test-first', 'plan']


@dataclass(frozen=True)
class Intent:
    """Host-classified facts about the requested target, not ambient projects."""

    kind: IntentKind
    hint: Route | None = None
    operation: Operation | None = None
    existing_change: bool = False
    mandate_known: bool = True
    risky: bool = False
    reversible: bool = True
    dependent: bool = False
    project_requires_plan: bool = False
    material_effect: bool = False
    boundary_change: bool = False
    unresolved: tuple[str, ...] = ()
    missing_inputs: tuple[str, ...] = ()
    affected_evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class RouteDecision:
    route: Route
    operation: Operation | None
    work: Work
    hint_matches: bool | None
    holds: tuple[str, ...]
    required_contrasts: tuple[str, ...]
    preserve_ids_and_progress: bool
    invalidate_evidence: tuple[str, ...]
    stop_at: Literal['G21'] | None
    authorized: Literal[False] = False
    setup_required: Literal[False] = False


def qualify_route(intent: Intent) -> RouteDecision:
    """Qualify classified facts, not raw prose. A conflicting hint has no effect."""
    holds = list(intent.unresolved + intent.missing_inputs)
    if not intent.mandate_known:
        holds.insert(0, 'mandate')
    route: Route
    work: Work
    operation = intent.operation
    if intent.kind in ('question', 'diagnosis') or operation in ('ANALYZE', 'REVALIDATE'):
        work = 'read-only'
        if operation == 'REVALIDATE':
            route = 'REVALIDATE'
        elif operation == 'ANALYZE' or intent.kind == 'diagnosis':
            route = 'ANALYZE'
            if operation not in (None, 'ANALYZE'):
                holds.append('operation')
            operation = 'ANALYZE'
        else:
            route = 'ANSWER'
            if operation is not None:
                holds.append('operation')
            operation = None
    elif intent.existing_change or operation in ('CONTINUE', 'UPDATE'):
        route, work = 'RESUME', 'plan'
        if operation not in ('CONTINUE', 'UPDATE'):
            holds.append('operation')
            operation = None
    elif (
        operation == 'CREATE' or intent.project_requires_plan or intent.risky or not intent.reversible
        or intent.dependent or intent.material_effect or intent.boundary_change or intent.unresolved
    ):
        route, operation, work = 'FULL', 'CREATE', 'plan'
    elif intent.kind == 'editorial':
        route, work = 'DIRECT', 'editorial-only'
    else:
        route, work = 'FOCUSED', 'test-first'
    if operation in ('CONTINUE', 'UPDATE', 'REVALIDATE') and not intent.existing_change:
        holds.append('existing_change')
    return RouteDecision(
        route=route, operation=operation, work=work,
        hint_matches=None if intent.hint is None else intent.hint == route,
        holds=tuple(dict.fromkeys(holds)),
        required_contrasts=('at-boundary', 'just-over') if intent.boundary_change and work == 'plan' else (),
        preserve_ids_and_progress=intent.existing_change,
        invalidate_evidence=intent.affected_evidence if operation == 'UPDATE' and intent.existing_change else (),
        stop_at='G21' if work == 'plan' else None,
    )


GATES: tuple[tuple[str, str], ...] = (
    ('G00', 'mandate'), ('G01', 'route'), ('G02', 'authoritative-context'),
    ('G03', 'unknowns'), ('G04', 'acceptance-contrasts'), ('G05', 'decisions'),
    ('G06', 'brainstorm'), ('G07', 'proposal'), ('G08', 'design'),
    ('G09', 'specs'), ('G10', 'rule-scenario-coverage'), ('G11', 'task-index'),
    ('G12', 'microcontracts'), ('G13', 'resize'), ('G14', 'dag-contention'),
    ('G15', 'skills'), ('G16', 'profiles'), ('G17', 'host-compatibility'),
    ('G18', 'structural-checks'), ('G19', 'semantic-checks'),
    ('G20', 'independent-review'), ('G21', 'clean-session-consumption'),
)


@dataclass(frozen=True)
class SequenceDecision:
    next_gate: str | None
    next_action: str | None
    unexpected_gate: str | None = None
    authorized: Literal[False] = False

    @property
    def handoff_ready(self) -> bool:
        return self.next_gate is None and self.unexpected_gate is None


def qualify_sequence(observed: tuple[str, ...]) -> SequenceDecision:
    """Consume the ordered G00–G21 acceptance prefix, not artifact creation order."""
    for index, (gate, action) in enumerate(GATES):
        if index >= len(observed):
            return SequenceDecision(gate, action)
        if observed[index] != gate:
            return SequenceDecision(gate, action, observed[index])
    return SequenceDecision(None, None, observed[len(GATES)] if len(observed) > len(GATES) else None)


type ArtifactMode = Literal['openspec-managed', 'standalone', 'import']
type ArtifactStatus = Literal['authoring', 'blocked', 'managed-handoff', 'structure-only', 'pending']


@dataclass(frozen=True)
class IdentityDecision:
    mode: ArtifactMode
    status: ArtifactStatus
    issues: tuple[str, ...] = ()
    transfer_ready: bool = False
    authorized: Literal[False] = False


@dataclass(frozen=True)
class ManagedBinding:
    root: str
    change_id: str
    change_path: str
    schema: str
    schema_origin: str
    bundle_path: str
    bundle_version: str
    schema_version: str
    bundle_pin: str
    owner: str
    output_paths: tuple[str, ...]
    task_index: str


@dataclass(frozen=True)
class BundleReference:
    """Independently approved reference, not a pin asserted by the candidate."""

    path: str
    version: str
    schema_version: str
    pin: str


@dataclass(frozen=True)
class ManagedDiscovery:
    """The caller labels each observed native discovery, not the identity itself."""

    binding: ManagedBinding
    editable_indexes: tuple[str, ...]
    observation_id: str
    reference: BundleReference | None = None


@dataclass(frozen=True)
class NativeStatus:
    apply_requires: tuple[str, ...]
    artifacts: tuple[tuple[str, str], ...]
    is_planning_complete: bool
    root: str = ''
    change_path: str = ''
    schema: str = ''


@dataclass(frozen=True)
class ArtifactStage:
    native: NativeStatus
    issues: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return not self.issues


_REFERENCE_PLAN_ROLES = ('brainstorm', 'proposal', 'design', 'specs', 'tasks', 'plan')


def check_artifact_stage(native: NativeStatus) -> ArtifactStage:
    """Check the reviewed reference's plan stage, not engine completion or Apply."""
    issues: list[str] = []
    if native.apply_requires != ('plan',):
        issues.append('apply_requires')
    artifacts = dict(native.artifacts)
    if len(artifacts) != len(native.artifacts):
        issues.append('artifacts.duplicate')
    for artifact in _REFERENCE_PLAN_ROLES:
        if artifacts.get(artifact) != 'done':
            issues.append(f'artifacts.{artifact}')
    return ArtifactStage(native, tuple(issues))


@dataclass(frozen=True)
class PlanIdentity:
    """Digest of the exact checked artifact set and its current planning snapshot."""

    input_sha256: str
    snapshot: str
    change_id: str
    rules: tuple[str, ...]
    holds: tuple[str, ...]


type Validator = Literal['openspec-validate', 'bridge-planning']


@dataclass(frozen=True)
class ValidationObservation:
    binding: ManagedBinding
    input_sha256: str
    passed: bool
    validator: Validator
    strict: bool = False
    marked: bool = False
    require_skills: bool = False
    require_coverage: bool = False


@dataclass(frozen=True)
class ManagedHandoff:
    discovery: ManagedDiscovery
    listed_change_ids: tuple[str, ...]
    native: NativeStatus | None
    plan: PlanIdentity
    strict: ValidationObservation | None
    bridge: ValidationObservation | None
    fresh_read: PlanIdentity | None


def _text(value: str) -> bool:
    return bool(value and value == value.strip() and len(value.splitlines()) == 1 and '\x00' not in value)


def _absolute(value: str) -> PurePath | None:
    if not _text(value):
        return None
    path = PureWindowsPath(value) if PureWindowsPath(value).drive and not value.startswith('/') else PurePosixPath(value)
    if path.is_absolute() and '..' not in path.parts and str(path) == value:
        return path
    return None


def _sha256(value: str) -> bool:
    return re.fullmatch(r'[0-9a-f]{64}', value) is not None


def _binding_changes(before: ManagedBinding, after: ManagedBinding) -> tuple[str, ...]:
    changed: list[str] = []
    for field in fields(before):
        if field.name == 'output_paths':
            different = sorted(before.output_paths) != sorted(after.output_paths)
        else:
            different = cast(object, getattr(before, field.name)) != cast(object, getattr(after, field.name))
        if different:
            changed.append(field.name)
    return tuple(changed)


def _discovery_issues(discovery: ManagedDiscovery) -> tuple[str, ...]:
    binding = discovery.binding
    root = _absolute(binding.root)
    change = _absolute(binding.change_path)
    paths = tuple(_absolute(path) for path in binding.output_paths)
    issues: list[str] = []
    if root is None:
        issues.append('root')
    if not _text(binding.change_id) or binding.change_id in ('.', '..') or re.search(r'[/\\]', binding.change_id):
        issues.append('change_id')
    if change is None or (root is not None and (change == root or not change.is_relative_to(root))):
        issues.append('change_path')
    if _absolute(binding.bundle_path) is None:
        issues.append('bundle_path')
    for name, value in (
        ('schema', binding.schema), ('schema_origin', binding.schema_origin), ('bundle_version', binding.bundle_version),
        ('schema_version', binding.schema_version), ('owner', binding.owner),
    ):
        if not _text(value):
            issues.append(name)
    if re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', binding.bundle_pin) is None:
        issues.append('bundle_pin')
    if not paths or len(set(paths)) != len(paths) or any(
        path is None or (change is not None and (path == change or not path.is_relative_to(change)))
        for path in paths
    ):
        issues.append('output_paths')
    if change is not None:
        relative_paths = {
            path.relative_to(change).parts for path in paths if path is not None and path.is_relative_to(change)
        }
        for role in _REFERENCE_PLAN_ROLES:
            present = (
                any(len(parts) == 3 and parts[0] == 'specs' and parts[2] == 'spec.md' for parts in relative_paths)
                if role == 'specs' else (f'{role}.md',) in relative_paths
            )
            if not present:
                issues.append(f'output_paths.{role}')
    if (
        not binding.task_index or binding.task_index not in binding.output_paths
        or (change is not None and binding.task_index != str(change / 'tasks.md'))
    ):
        issues.append('task_index')
    if discovery.editable_indexes != (binding.task_index,):
        issues.append('editable_indexes')
    if not _text(discovery.observation_id):
        issues.append('observation_id')
    reference = discovery.reference
    if reference is None:
        issues.append('reference')
    else:
        for name, observed, expected in (
            ('bundle_path', binding.bundle_path, reference.path),
            ('bundle_version', binding.bundle_version, reference.version),
            ('schema_version', binding.schema_version, reference.schema_version),
            ('bundle_pin', binding.bundle_pin, reference.pin),
        ):
            if observed != expected:
                issues.append(f'reference.{name}')
    return tuple(issues)


def qualify_managed_authoring(discovery: ManagedDiscovery) -> IdentityDecision:
    issues = _discovery_issues(discovery)
    return IdentityDecision('openspec-managed', 'blocked' if issues else 'authoring', issues)


def qualify_managed_handoff(before: ManagedDiscovery, evidence: ManagedHandoff) -> IdentityDecision:
    binding = before.binding
    issues = list(_discovery_issues(before) + _discovery_issues(evidence.discovery))
    issues.extend(_binding_changes(binding, evidence.discovery.binding))
    if evidence.discovery.observation_id == before.observation_id:
        issues.append('rediscovery')
    if evidence.discovery.reference != before.reference:
        issues.append('reference')
    if evidence.listed_change_ids.count(binding.change_id) != 1:
        issues.append('native_listing')
    native = evidence.native
    if native is None:
        issues.append('native_status')
    else:
        issues.extend(check_artifact_stage(native).issues)
        for name, observed, expected in (
            ('root', native.root, binding.root),
            ('change_path', native.change_path, binding.change_path),
            ('schema', native.schema, binding.schema),
        ):
            if observed != expected:
                issues.append(f'native_status.{name}')
    plan = evidence.plan
    if plan.change_id != binding.change_id:
        issues.append('plan.change_id')
    if not _sha256(plan.input_sha256):
        issues.append('plan.input_sha256')
    if not _sha256(plan.snapshot):
        issues.append('plan.snapshot')
    for name, validator, observation in (
        ('strict_validation', 'openspec-validate', evidence.strict),
        ('bridge_planning', 'bridge-planning', evidence.bridge),
    ):
        if observation is None:
            issues.append(name)
            continue
        if observation.validator != validator:
            issues.append(f'{name}.validator')
        if not observation.passed:
            issues.append(name)
        if validator == 'openspec-validate' and observation.strict is not True:
            issues.append('strict_validation.strict')
        if observation.input_sha256 != plan.input_sha256:
            issues.append(f'{name}.input_sha256')
        issues.extend(f'{name}.{field}' for field in _binding_changes(binding, observation.binding))
    if evidence.bridge is not None:
        if not evidence.bridge.marked:
            issues.append('bridge_planning.marked')
        if not evidence.bridge.require_skills:
            issues.append('bridge_planning.require_skills')
        if not evidence.bridge.require_coverage:
            issues.append('bridge_planning.require_coverage')
    if evidence.fresh_read != plan:
        issues.append('fresh_read')
    return IdentityDecision(
        'openspec-managed', 'blocked' if issues else 'managed-handoff', tuple(dict.fromkeys(issues)),
    )


@dataclass(frozen=True)
class StandaloneDiscovery:
    source: str
    owner: str
    editable_sources: tuple[str, ...]
    explicit: bool
    permitted: bool
    observation_id: str
    project_change: bool = False
    openspec_root: str | None = None


def qualify_standalone(
    discovery: StandaloneDiscovery, *, before: StandaloneDiscovery | None = None, structure_passed: bool = False,
) -> IdentityDecision:
    def issues_for(source: StandaloneDiscovery) -> tuple[str, ...]:
        return tuple(name for name, valid in (
            ('source', _absolute(source.source) is not None),
            ('owner', _text(source.owner)),
            ('editable_sources', source.editable_sources == (source.source,)),
            ('explicit', source.explicit),
            ('permitted', source.permitted),
            ('observation_id', _text(source.observation_id)),
            ('project_change', not source.project_change),
            ('openspec_root', source.openspec_root is None),
        ) if not valid)

    issues = list(issues_for(discovery))
    if before is not None:
        issues.extend(issues_for(before))
        if before.observation_id == discovery.observation_id:
            issues.append('rediscovery')
        if before.source != discovery.source:
            issues.append('source')
        if before.owner != discovery.owner:
            issues.append('owner')
        if not structure_passed:
            issues.append('structure')
    status: ArtifactStatus = 'authoring' if before is None else 'structure-only'
    return IdentityDecision('standalone', 'blocked' if issues else status, tuple(dict.fromkeys(issues)))


type TaskProgress = tuple[str, Literal['open', 'in-progress', 'done']]


@dataclass(frozen=True)
class ImportRequest:
    source: str
    owner: str
    source_sha256: str
    transfer_permitted: bool
    destination: ManagedDiscovery | None
    source_progress: tuple[TaskProgress, ...]
    destination_progress: tuple[TaskProgress, ...] | None
    previous_snapshot: str | None = None


@dataclass(frozen=True)
class ImportSourceObservation:
    """Post-transfer source readback correlated with destination rediscovery."""

    source: str
    owner: str
    source_sha256: str
    destination: ManagedBinding
    observation_id: str
    editable: bool


@dataclass(frozen=True)
class ImportEvidence:
    handoff: ManagedHandoff
    source_sha256: str
    destination_progress: tuple[TaskProgress, ...]
    links_reconciled: bool
    holds_for_snapshot: str | None
    source_after: ImportSourceObservation | None = None


def qualify_import(request: ImportRequest, evidence: ImportEvidence | None = None) -> IdentityDecision:
    """Check transfer prerequisites, then independently qualify the new destination."""
    issues: list[str] = []
    if _absolute(request.source) is None:
        issues.append('source')
    if not _text(request.owner):
        issues.append('owner')
    if not _sha256(request.source_sha256):
        issues.append('source_sha256')
    if not request.transfer_permitted:
        issues.append('transfer_permission')
    destination = request.destination
    if destination is None:
        issues.append('destination')
    else:
        issues.extend(_discovery_issues(destination))
        if request.source in destination.binding.output_paths:
            issues.append('source')
    progress = dict(request.source_progress)
    if len(progress) != len(request.source_progress) or any(not _text(task) for task in progress):
        issues.append('source_progress')
    proposed = request.destination_progress
    if proposed is None or len(proposed) != len(progress) or dict(proposed) != progress:
        issues.append('destination_progress')
    if issues or destination is None:
        return IdentityDecision('import', 'pending', tuple(dict.fromkeys(issues)))
    if evidence is None:
        return IdentityDecision('import', 'pending', ('destination_handoff',), transfer_ready=True)
    if evidence.source_sha256 != request.source_sha256:
        issues.append('source_sha256')
    if len(evidence.destination_progress) != len(progress) or dict(evidence.destination_progress) != progress:
        issues.append('destination_progress')
    if not evidence.links_reconciled:
        issues.append('links')
    source_after = evidence.source_after
    rediscovery = evidence.handoff.discovery
    if source_after is None:
        issues.append('source_after')
    else:
        for field, observed, expected in (
            ('source', source_after.source, request.source),
            ('owner', source_after.owner, request.owner),
            ('source_sha256', source_after.source_sha256, request.source_sha256),
            ('observation_id', source_after.observation_id, rediscovery.observation_id),
        ):
            if observed != expected:
                issues.append(f'source_after.{field}')
        if _binding_changes(rediscovery.binding, source_after.destination):
            issues.append('source_after.destination')
        if source_after.editable is not False:
            issues.append('source_after.editable')
    snapshot = evidence.handoff.plan.snapshot
    if snapshot == request.previous_snapshot:
        issues.append('snapshot')
    if evidence.holds_for_snapshot != snapshot:
        issues.append('holds_for_snapshot')
    result = qualify_managed_handoff(destination, evidence.handoff)
    issues.extend(result.issues)
    if issues:
        return IdentityDecision('import', 'pending', tuple(dict.fromkeys(issues)))
    return result
