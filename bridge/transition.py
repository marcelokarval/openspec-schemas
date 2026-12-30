"""Deterministic 5.2 policy rehearsal. All inputs are synthetic in-memory records.

There is no installer, Git or filesystem I/O, real-host evidence or authority
API here. A successful checkpoint is local to one rehearsal.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
import json
import re
from typing import ClassVar


Files = tuple[tuple[str, str], ...]
_ORDER = ("upstream", "clone", "switch", "activate")
_READBACKS = ("review", "verify", "retrospective", "reverify")
_ITEM_KINDS = frozenset(("unpushed", "staged", "unstaged", "untracked", "ignored", "linked", "unique"))
# Match the registry's global IDs without using its filesystem-backed verifier.
_GLOBAL_SKILL_ID = re.compile(r"global:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
# Logical fixture roles only; not a mapping to an operator's discovery directory.
_BOOTSTRAP_FILES = frozenset(("AGENTS.md", "policy.md", "bootstrap.md", "catalog.md"))


class _Offline:
    execution_authorized: ClassVar[bool] = False
    live_level: ClassVar[None] = None


@dataclass(frozen=True)
class Installation(_Offline):
    status: str
    settings: Files
    previous: str | None
    installed: str


def install(settings: Files, reviewed: str, *, interrupted: bool = False) -> Installation:
    """Change only the fixture's owned selection; model interruption after the write."""
    new = dict(settings)
    if not reviewed or len(new) != len(settings):
        return Installation("install-input", settings, None, reviewed)
    previous = new.get("bridge")
    new["bridge"] = reviewed
    return Installation("install-interrupted" if interrupted else "installed",
                        tuple(sorted(new.items())), previous, reviewed)


def restore(installation: Installation, current: Files, *, approved: bool = False) -> Installation:
    """Restore or remove only the unchanged owned entry; retain unrelated late writes."""
    if not approved:
        return replace(installation, status="recovery-unapproved", settings=current)
    settings = dict(current)
    if (installation.status not in ("installed", "install-interrupted")
            or len(settings) != len(current) or settings.get("bridge") != installation.installed):
        return replace(installation, status="unique-settings", settings=current)
    if installation.previous is None:
        del settings["bridge"]
    else:
        settings["bridge"] = installation.previous
    return replace(installation, status="restored", settings=tuple(sorted(settings.items())))


@dataclass(frozen=True)
class Change:
    tasks: tuple[str, ...]
    contrasts: tuple[str, ...]
    candidate: str
    verdict: str


@dataclass(frozen=True)
class Handoff:
    host: str
    session: str
    actor: str
    root: str
    change: Change
    history: tuple[str, ...] = ()


@dataclass(frozen=True)
class Workspace:
    root: str
    files: Files


@dataclass(frozen=True)
class FixtureGrant:
    host: str
    session: str
    root: str
    candidate: str
    writes: tuple[str, ...]


@dataclass(frozen=True)
class Readback:
    phase: str
    id: str
    session: str
    actor: str
    candidate: str
    verdict: str


@dataclass(frozen=True)
class Journey(_Offline):
    status: str
    workspace: Workspace
    completed: tuple[str, ...] = ()
    change: Change | None = None


def _fixture_path(path: str) -> bool:
    return "\\" not in path and "\0" not in path and not {"", ".", ".."}.intersection(path.split("/"))


def _unambiguous_files(files: Files) -> bool:
    paths = {path for path, _ in files}
    return (len(paths) == len(files)
            and all(_fixture_path(path) and path.isprintable() for path in paths)
            and not any(path[:i] in paths for path in paths for i, char in enumerate(path) if char == "/"))


def rehearse(plan: Handoff, consumer: Handoff | None, workspace: Workspace, grant: FixtureGrant | None,
             edits: Files, proof: tuple[Readback, ...]) -> Journey:
    """Bind a fresh consumer and a scoped edit to a separately read-back fixture candidate."""
    change = plan.change
    if (consumer is None or consumer.history or consumer.change != change or change.verdict != "pass"
            or not change.tasks or not change.contrasts
            or not all((plan.host, plan.session, plan.actor, plan.root,
                        consumer.host, consumer.session, consumer.actor, consumer.root))
            or plan.host == consumer.host or plan.session == consumer.session or plan.root == consumer.root):
        return Journey("consumer-unproven", workspace)
    files = dict(workspace.files)
    paths = tuple(path for path, _ in edits)
    done = ("consume",)
    if (grant is None or (grant.host, grant.session, grant.root, grant.candidate)
            != (consumer.host, consumer.session, consumer.root, change.candidate)
            or consumer.root != workspace.root or len(files) != len(workspace.files)
            or not paths or len(set(paths)) != len(paths)
            or len(set(grant.writes)) != len(grant.writes) or not all(map(_fixture_path, grant.writes))
            or not set(paths) <= set(grant.writes) <= files.keys()):
        return Journey("fixture-scope", workspace, done)
    files.update(edits)
    result = Workspace(workspace.root, tuple(sorted(files.items())))
    actual = sha256(json.dumps(result.files, separators=(",", ":")).encode("ascii")).hexdigest()
    if actual != change.candidate:
        return Journey("candidate-drift", workspace, done)

    done += ("execute",)
    actors = {plan.actor, consumer.actor}
    sessions = {plan.session, consumer.session}
    ids: set[str] = set()
    verifier: tuple[str, str] | None = None
    for n, phase in enumerate(_READBACKS):
        if n >= len(proof):
            return Journey(f"readback-{phase}", result, done)
        event = proof[n]
        identity = (event.actor, event.session)
        wrong_identity = (event.actor in actors or event.session in sessions) if verifier is None else identity != verifier
        if (event.phase != phase or (event.candidate, event.verdict) != (actual, change.verdict)
                or not all((event.id, *identity)) or event.id in ids or wrong_identity):
            return Journey(f"readback-{phase}", result, done)
        if phase == "verify":
            verifier = identity
        actors.add(event.actor)
        sessions.add(event.session)
        ids.add(event.id)
        done += (phase,)
    if len(proof) != len(_READBACKS):
        return Journey("readback-extra", result, done)
    return Journey("rehearsed", result, done, change)


@dataclass(frozen=True)
class Source:
    origin: str
    revision: str
    files: Files


@dataclass(frozen=True)
class Item:
    path: str
    kinds: tuple[str, ...]
    disposition: str


@dataclass(frozen=True)
class MergeProof:
    id: str
    target: str
    commits: tuple[str, ...]
    paths: tuple[str, ...]
    checks_passed: bool
    merged_revision: str | None


@dataclass(frozen=True)
class GitFixture:
    reviewed: Source
    remote: Source
    local: Files
    inventory: tuple[Item, ...]
    commits: tuple[str, ...]
    approved_pr: str | None
    merge: MergeProof | None
    complete: bool = True

    def hold(self) -> str | None:
        by_path = {item.path: item for item in self.inventory}
        if (not self.complete or len(by_path) != len(self.inventory)
                or any(not item.path or not item.kinds or not set(item.kinds) <= _ITEM_KINDS
                       or item.disposition not in ("integrate", "exclude", "retain")
                       or (item.disposition == "integrate" and
                           not set(item.kinds).isdisjoint(("ignored", "linked", "unique")))
                       or ("unique" in item.kinds and item.disposition != "retain")
                       for item in self.inventory)):
            return "inventory"
        if (self.remote != self.reviewed or not self.reviewed.origin or not self.reviewed.revision
                or not self.reviewed.files or len(dict(self.reviewed.files)) != len(self.reviewed.files)):
            return "remote-tree"
        if self.local != self.reviewed.files:
            return "local-drift"
        integrate = {item.path for item in self.inventory if item.disposition == "integrate"}
        private = by_path.keys() - integrate
        tracked = dict(self.reviewed.files)
        if not integrate <= tracked.keys() or not private.isdisjoint(tracked):
            return "inventory"
        if not integrate:
            return "parity-proof" if self.commits or self.merge is not None or self.approved_pr else None
        proof = self.merge
        if (proof is None or not self.approved_pr or not self.commits or not all(self.commits)
                or len(set(self.commits)) != len(self.commits)
                or (proof.id, proof.target, proof.commits, proof.merged_revision)
                != (self.approved_pr, "default", self.commits, self.reviewed.revision)
                or not proof.checks_passed or len(proof.paths) != len(integrate) or set(proof.paths) != integrate):
            return "merge-proof"
        return None


@dataclass(frozen=True)
class Directory:
    identity: str
    files: Files
    link: bool = False


@dataclass(frozen=True)
class Checkout:
    tree: Directory
    source: Source
    clean: bool


@dataclass(frozen=True)
class FileSystemFixture:
    active: Directory | None
    preserved: Directory | None = None
    clone: Checkout | None = None
    destination_occupied: bool = False
    clone_clean: bool = True
    clone_link: bool = False
    clone_approved: bool = True
    space: bool = True


@dataclass(frozen=True)
class SwitchChecks:
    required: tuple[str, ...]
    mapped: tuple[str, ...]
    quiescent: bool = True
    window: bool = True
    paired: bool = True
    filesystem_safe: bool = True
    recovery_entry: bool = True
    activation_approved: bool = True


@dataclass(frozen=True)
class Consumer:
    name: str
    session: str
    roots: tuple[str, ...]
    languages: tuple[str, ...]
    mandatory: tuple[str, ...]
    none_reason: str
    pins: Files
    links_resolved: bool = True


@dataclass(frozen=True)
class Benchmark:
    environment: str
    pairs: int
    verdict: str


@dataclass(frozen=True)
class Continuity:
    allowlist: Files
    observed: Files
    consumers: tuple[Consumer, ...]
    benchmark: Benchmark | None
    required_skills: tuple[str, ...]
    required_pins: Files


@dataclass(frozen=True)
class Transition(_Offline):
    git: GitFixture
    fs: FileSystemFixture
    checks: SwitchChecks
    continuity: Continuity
    hold: str | None = None
    completed: tuple[str, ...] = ()
    effects: tuple[str, ...] = ()
    frozen_old: Directory | None = None
    frozen_upstream: GitFixture | None = None
    frozen_checkout: Checkout | None = None
    frozen_allowlist: Files = ()
    frozen_consumers: tuple[str, ...] = ()
    frozen_skills: tuple[str, ...] = ()
    frozen_pins: Files = ()


def _switch_ready(checks: SwitchChecks) -> bool:
    return bool(checks.required and len(set(checks.required)) == len(checks.required)
                and checks.mapped == checks.required and checks.quiescent and checks.window
                and checks.paired and checks.filesystem_safe and checks.recovery_entry
                and checks.activation_approved)


def _activation_ready(state: Transition, clone: Checkout) -> bool:
    # Only frozen inputs are available before renaming; observations belong to activation.
    proof = state.continuity
    allowlist, skills, pins = state.frozen_allowlist, state.frozen_skills, state.frozen_pins
    tracked = dict(clone.tree.files)
    pinned = dict(pins)
    # The fixture library under skills/ includes its references, not just entry points.
    skill_tree = {path for path in tracked if path.startswith("skills/")}
    return bool((proof.allowlist, proof.required_skills, proof.required_pins) == (allowlist, skills, pins)
                and len(allowlist) == len(_BOOTSTRAP_FILES)
                and dict(allowlist).keys() == _BOOTSTRAP_FILES
                and all(content.strip() for _, content in allowlist)
                and skills and len(set(skills)) == len(skills)
                and pins and _unambiguous_files(pins)
                and skill_tree <= pinned.keys()
                and all(tracked.get(path) == content for path, content in pins)
                and all(_GLOBAL_SKILL_ID.fullmatch(skill)
                        and pinned.get(f"skills/{skill.removeprefix('global:')}/SKILL.md", "").strip()
                        for skill in skills))


def _activate(state: Transition, clone: Checkout) -> Transition:
    proof = state.continuity
    if not state.frozen_allowlist or proof.allowlist != state.frozen_allowlist:
        return replace(state, hold="bootstrap-surface")
    # The observed tree may include an intervening write. Preserve it on hold
    # rather than replacing it with the requested bootstrap tree.
    new = Directory("new-tree", proof.observed)
    written = replace(state, fs=replace(state.fs, active=new), effects=(*state.effects, "activate"))
    if proof.observed != state.frozen_allowlist or len(dict(proof.observed)) != len(proof.observed):
        return replace(written, hold="bootstrap-surface")
    paths = dict(clone.tree.files)
    reads = proof.consumers
    if (not state.frozen_skills or not state.frozen_pins
            or (proof.required_skills, proof.required_pins) != (state.frozen_skills, state.frozen_pins)
            or tuple(item.name for item in reads) != state.frozen_consumers
            or len({item.session for item in reads}) != len(reads)
            or any(not item.session or item.roots != (clone.tree.identity,)
                   or len(item.languages) != 2 or set(item.languages) != {"pt-BR", "en"}
                   or item.mandatory != state.frozen_skills or item.pins != state.frozen_pins
                   or not item.none_reason.strip() or not item.links_resolved
                   or len(dict(item.pins)) != len(item.pins)
                   or any(paths.get(path) != pin for path, pin in item.pins)
                   for item in reads)):
        return replace(written, hold="consumer-readback")
    benchmark = proof.benchmark
    if (benchmark is None or (benchmark.environment, benchmark.pairs) != ("fixture", 144)
            or benchmark.verdict not in ("gain", "no-gain")):
        return replace(written, hold="benchmark-proof")
    return written


def advance(state: Transition, stage: str, *, fault: str | None = None) -> Transition:
    """Attempt one ordered stage. No held or interrupted attempt releases a successor."""
    if state.hold is not None:
        return state
    n = len(state.completed)
    if n >= len(_ORDER) or state.completed != _ORDER[:n] or stage != _ORDER[n]:
        return replace(state, hold="out-of-order")
    if fault not in (None, "before", "after") and (fault != "create" or stage != "switch"):
        raise ValueError("unknown fixture fault")
    if fault == "before":
        return replace(state, hold=f"{stage}-interrupted")
    issue = state.git.hold()
    if issue is not None:
        return replace(state, hold=issue)
    fs, checks = state.fs, state.checks
    if stage == "upstream":
        if fs.active is None or not fs.active.identity or fs.active.link or not _unambiguous_files(fs.active.files):
            return replace(state, hold="active-drift")
        active = dict(fs.active.files)
        tracked = dict(state.git.local)  # Git hold has already matched local to reviewed.
        if any(active.get(path) != content for path, content in tracked.items()):
            return replace(state, hold="active-drift")
        classified_extras = {item.path for item in state.git.inventory if item.disposition in ("exclude", "retain")}
        if not active.keys() - tracked.keys() <= classified_extras:
            return replace(state, hold="inventory")
        proof = state.continuity
        next_state = replace(state, frozen_old=fs.active, frozen_upstream=state.git,
                             frozen_allowlist=proof.allowlist, frozen_consumers=checks.required,
                             frozen_skills=proof.required_skills, frozen_pins=proof.required_pins)
    else:
        if state.git != state.frozen_upstream:
            return replace(state, hold="upstream-drift")
        if stage in ("clone", "switch") and (fs.active is None or fs.active != state.frozen_old):
            return replace(state, hold="active-drift")
        if stage == "clone":
            if fs.destination_occupied or fs.clone is not None:
                return replace(state, hold="clone-occupied")
            if not fs.space or not fs.clone_approved:
                return replace(state, hold="clone-preconditions")
            remote = state.git.remote
            clone = Checkout(Directory("clone-tree", remote.files, fs.clone_link), remote, fs.clone_clean)
            next_state = replace(state, fs=replace(fs, clone=clone), effects=(*state.effects, "clone"))
            if not clone.clean or clone.tree.link or (fs.active is not None and clone.tree.identity == fs.active.identity):
                return replace(next_state, hold="clone-readback")
            next_state = replace(next_state, frozen_checkout=clone)
        else:
            if fs.clone is None or fs.clone != state.frozen_checkout:
                return replace(state, hold="clone-readback")
            if (not _switch_ready(checks) or checks.required != state.frozen_consumers or not fs.space
                    or state.frozen_old is None or "new-tree" in (fs.clone.tree.identity, state.frozen_old.identity)):
                return replace(state, hold="switch-preconditions")
            if stage == "switch":
                if fs.preserved is not None:
                    return replace(state, hold="switch-collision")
                if not _activation_ready(state, fs.clone):
                    return replace(state, hold="activation-preconditions")
                preserved = replace(fs, active=None, preserved=fs.active)
                next_state = replace(state, fs=preserved, effects=(*state.effects, "rename", "observe-preserved"))
                if fault == "create":
                    return replace(next_state, hold="creation-interrupted")
                next_state = replace(next_state, fs=replace(preserved, active=Directory("new-tree", ())),
                                     effects=(*next_state.effects, "mkdir"))
            else:
                if fs.active != Directory("new-tree", ()) or fs.preserved != state.frozen_old:
                    return replace(state, hold="active-drift")
                next_state = _activate(state, fs.clone)
    if fault == "after":
        return replace(next_state, hold=f"{stage}-interrupted")
    if next_state.hold is not None:
        return next_state
    return replace(next_state, completed=(*state.completed, stage))


def recover(state: Transition, *, approved: bool = False) -> Transition:
    """Restore after interrupted creation only, without occupying a nonvacant path."""
    if not approved:
        return replace(state, hold="recovery-unapproved")
    fs = state.fs
    if (state.effects[-2:] != ("rename", "observe-preserved") or fs.active is not None
            or fs.preserved is None or fs.preserved != state.frozen_old or not state.checks.quiescent
            or not state.checks.recovery_entry or not state.checks.filesystem_safe):
        return replace(state, hold="recovery-unsafe")
    restored = replace(fs, active=fs.preserved, preserved=None)
    return replace(state, fs=restored, hold="restored-recheck", effects=(*state.effects, "restore"))
