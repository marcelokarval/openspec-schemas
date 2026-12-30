#!/usr/bin/env python3
"""Validate bounded local records, not the truth of self-reported evidence."""
from __future__ import annotations

import argparse
from collections.abc import Callable, Collection, Mapping, Sequence
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from typing import TYPE_CHECKING, Literal, NamedTuple, TypeAlias, TypeGuard, TypedDict, cast

if TYPE_CHECKING:
    from candidate_coverage import CoverageResult, CoverageScope
    from rule_contract import Policy
    from task_dag import Checkboxes, TaskPlan, Graph

# The guard is read-only even when called without python -B.
sys.dont_write_bytecode = True

REQUIRED_ARTIFACTS = ('brainstorm.md', 'proposal.md', 'design.md', 'tasks.md', 'plan.md')


class Invalid(Exception):
    """Invalid input whose details are not safe or useful to echo."""


class InvalidContract(Invalid):
    """Invalid contract with a bounded user-facing diagnostic."""


class KnownContract(Invalid):
    """Identify a known guard-owned failure without carrying free text."""

    def __init__(self, reason: str) -> None:
        self.reason = reason


class ClaimCollision(Invalid):
    """Identify conflicting task claims without including their free text."""

    def __init__(self, first: str, second: str) -> None:
        self.first, self.second = first, second


class InvalidMarkup(Invalid):
    """Markup error attributes produced by the parser, not exception prose."""

    def __init__(self, artifact: str, line: int, kind: str) -> None:
        self.artifact, self.line, self.kind = artifact, line, kind


class InvalidRuleDiagnostic(Invalid):
    """Typed rule failure carried independently from exception prose."""

    def __init__(self, kind: str, first: str, second: str, task: str) -> None:
        self.kind, self.first, self.second, self.task = kind, first, second, task


class InvalidTaskDiagnostic(Invalid):
    """Typed task-parser failure, independent of exception prose."""

    def __init__(self, kind: str, task: str, field_name: str, line: int, related: str) -> None:
        self.kind, self.task, self.field_name, self.line, self.related = kind, task, field_name, line, related


class InvalidGraphDiagnostic(Invalid):
    """Typed graph failure, containing only task IDs and a fixed kind."""

    def __init__(self, kind: str, ids: Sequence[str], artifact: str, line: int,
                 related: Sequence[str]) -> None:
        self.kind, self.ids, self.artifact, self.line, self.related = kind, tuple(ids), artifact, line, tuple(related)


class StaleCandidate(Invalid):
    """A reviewed candidate digest no longer matches the current input."""


class StaleProjection(Invalid):
    """A projection receipt belongs to another snapshot."""


class IndeterminateHolds(Invalid):
    """Decision holds were not confirmed for this snapshot."""


class CoverageNotQualified(Invalid):
    """Carry bounded, authorized coverage failures to the diagnostic adapter."""

    def __init__(self, omissions: list[tuple[str, str | None]],
                 uncertainties: list[tuple[str, str | None]], paths: set[str]) -> None:
        self.omissions, self.uncertainties, self.paths = omissions, uncertainties, paths


class InvalidScenario(Invalid):
    """A structured scenario ID error, without untrusted source text."""

    def __init__(self, reason: str, line: int) -> None:
        self.reason = reason
        self.line = line


class InvalidDecision(Invalid):
    """A structured decision failure without untrusted source text."""

    def __init__(self, line: int) -> None:
        self.line = line


class InvalidDuplicateRule(Invalid):
    """A structured duplicate rule failure without a source path."""

    def __init__(self, rule: str, line: int) -> None:
        self.rule = rule
        self.line = line


class RuleBlocked(Invalid):
    """A valid rule contract blocks verification for the supplied task IDs."""

    def __init__(self, task_ids: list[str]) -> None:
        self.task_ids = task_ids


class CoverageIssueRequired(TypedDict):
    reason: str


class CoverageIssue(CoverageIssueRequired, total=False):
    """One bounded coverage reason and, when authorized, its relative path."""

    path: str


class CoverageCategory(TypedDict):
    """Observed count and bounded deterministic details."""

    observed: int
    details: list[CoverageIssue]
    truncated: bool


class CoverageFailure(TypedDict):
    state: Literal['incomplete', 'indeterminate']
    omissions: CoverageCategory
    uncertainties: CoverageCategory


class GuardDiagnosticRequired(TypedDict):
    status: Literal['error']
    message: str
    code: str


class GuardDiagnostic(GuardDiagnosticRequired, total=False):
    """The additive error wire; successful reports retain their legacy type."""

    context: dict[str, str]
    coverage: CoverageFailure
    reason: str
    rule_blocked_tasks: list[str]
    rule_blocked_observed: int
    rule_blocked_truncated: bool


def serialize_diagnostic(diagnostic: GuardDiagnostic) -> str:
    """Serialize the typed error envelope as one JSON object."""
    return json.dumps(diagnostic)


def coverage_diagnostic(omissions: Sequence[tuple[str, str | None]],
                        uncertainties: Sequence[tuple[str, str | None]],
                        authorized_paths: Collection[str]) -> GuardDiagnostic:
    """Construct a bounded coverage error; it performs no inventory or file reads."""
    if not omissions and not uncertainties:
        raise ValueError('coverage failure needs at least one observed issue')

    def category(issues: Sequence[tuple[str, str | None]]) -> CoverageCategory:
        details: list[CoverageIssue] = []
        for reason, path in issues:
            if not re.fullmatch(r'[a-z][a-z0-9_]{0,63}', reason):
                raise ValueError('invalid coverage reason')
            issue: CoverageIssue = {'reason': reason}
            if (isinstance(path, str) and len(path) <= 1024 and path in authorized_paths
                    and re.fullmatch(r'[A-Za-z0-9_@+.-]+(?:/[A-Za-z0-9_@+.-]+)*', path)
                    and all(part not in ('.', '..') for part in path.split('/'))):
                issue['path'] = path
            details.append(issue)
        details.sort(key=lambda item: (item['reason'], item.get('path', '')))
        return {'observed': len(issues), 'details': details[:16], 'truncated': len(issues) > 16}

    state: Literal['incomplete', 'indeterminate'] = 'indeterminate' if uncertainties else 'incomplete'
    return {'status': 'error', 'code': 'coverage_' + state, 'message': 'candidate coverage ' + state,
            'coverage': {'state': state, 'omissions': category(omissions),
                         'uncertainties': category(uncertainties)}}


MarkedPlan: TypeAlias = tuple[str, 'TaskPlan', 'Checkboxes']
GuardReport: TypeAlias = dict[str, object]


class ProjectionCapture(TypedDict):
    plan: TaskPlan
    boxes: Checkboxes
    graph: Graph
    snapshot: dict[str, str]
    blocked: list[str]


def projection_receipt(phase: str, plan_bytes: bytes, task_bytes: bytes, marked: MarkedPlan,
                       rule_sources: Mapping[str, bytes], blocked: Sequence[str],
                       identity: Sequence[str] = ()) -> ProjectionCapture:
    """Bind the actual validated inputs and retain their parsed graph for rendering."""
    from task_dag import derive_graph
    _, plan, boxes = marked
    rules = hashlib.sha256()
    for path, data in sorted(rule_sources.items()):
        raw = path.encode('utf-8')
        rules.update(len(raw).to_bytes(8, 'big') + raw + len(data).to_bytes(8, 'big') + data)
    rules.update(json.dumps(list(blocked), separators=(',', ':')).encode())
    fields = {'phase': phase, 'plan_sha256': hashlib.sha256(plan_bytes).hexdigest(),
              'tasks_sha256': hashlib.sha256(task_bytes).hexdigest(), 'rules_sha256': rules.hexdigest()}
    data = json.dumps([fields, list(identity)], sort_keys=True, separators=(',', ':')).encode()
    snapshot = {'id': hashlib.sha256(data).hexdigest(), **fields}
    return {'plan': plan, 'boxes': boxes, 'graph': derive_graph(plan, boxes),
            'snapshot': snapshot, 'blocked': list(blocked)}


class Arguments(argparse.Namespace):
    """Parsed guard command; repo and base are mandatory outside planning."""

    command: Literal['planning', 'preflight', 'candidate', 'verify', 'project']
    repo: str | None
    base: str | None
    change: str
    require_coverage: bool
    require_skills: bool = False
    phase: Literal['planning', 'preflight'] | None
    snapshot: str | None
    format: Literal['ascii', 'mermaid', 'json'] | None
    holds_for: str | None
    hold: list[str]


def git(root: Path, *args: str) -> str:
    """Read small ASCII Git output using isolated configuration and a timeout."""
    env = {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LC_ALL': 'C',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1', 'GIT_TERMINAL_PROMPT': '0',
           'GIT_ALLOW_PROTOCOL': ''}
    result = subprocess.run(['git', '-C', str(root), *args], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, timeout=5)
    if result.returncode or len(result.stdout) > 4096:
        raise Invalid()
    return result.stdout.decode('ascii').strip()


FileStamp: TypeAlias = tuple[int, int, int, int, int, int]
ReadStamps: TypeAlias = dict[tuple[Path, str], FileStamp]


def file_stamp(value: os.stat_result) -> FileStamp:
    return (value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def safe_read(root: Path, relative: object, *, stamps: ReadStamps | None = None) -> bytes:
    """Read one bounded, stable regular file without following symlinks."""
    if not isinstance(relative, str) or not relative or '\x00' in relative:
        raise Invalid()
    parts = relative.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise Invalid()
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        file_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            before = os.fstat(file_fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > 4 * 1024 * 1024:
                raise Invalid()
            chunks: list[bytes] = []
            remaining = before.st_size + 1
            while remaining:
                chunk = os.read(file_fd, min(remaining, 65536))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            after = os.fstat(file_fd)
            data = b''.join(chunks)
            if len(data) != before.st_size or file_stamp(before) != file_stamp(after):
                raise Invalid()
            if stamps is not None:
                key = (root, relative)
                if key in stamps and stamps[key] != file_stamp(after):
                    raise CoverageNotQualified([], [('inventory_unverified', None)], set())
                stamps[key] = file_stamp(after)
            return data
        finally:
            os.close(file_fd)
    finally:
        os.close(fd)


def check_read_stamps(stamps: ReadStamps) -> None:
    """Recheck canonical file identities without rereading their contents."""
    for (root, relative), expected in stamps.items():
        fd = -1
        try:
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            parts = relative.split('/')
            for part in parts[:-1]:
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = nxt
            entry = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            try:
                if file_stamp(os.fstat(entry)) != expected:
                    raise CoverageNotQualified([], [('inventory_unverified', None)], set())
            finally:
                os.close(entry)
        except OSError:
            raise CoverageNotQualified([], [('inventory_unverified', None)], set()) from None
        finally:
            if fd >= 0:
                os.close(fd)


def check_directory_stamps(stamps: ReadStamps) -> None:
    """Reopen enumerated directories without links and verify their identities."""
    for (root, relative), expected in stamps.items():
        fd = -1
        try:
            fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            for part in relative.split('/'):
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = nxt
            if file_stamp(os.fstat(fd)) != expected:
                raise CoverageNotQualified([], [('inventory_unverified', None)], set())
        except OSError:
            raise CoverageNotQualified([], [('inventory_unverified', None)], set()) from None
        finally:
            if fd >= 0:
                os.close(fd)


def absent(root: Path, relative: str) -> bool:
    """Check a validated relative path without following directory symlinks."""
    parts = relative.split('/')
    if not relative or any(p in ('', '.', '..') or '\x00' in p for p in parts):
        raise Invalid()
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            try:
                nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                return True
            os.close(fd)
            fd = nxt
        try:
            os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
            return False
        except FileNotFoundError:
            return True
    finally:
        os.close(fd)


def visible(text: str) -> list[str]:
    """Read legacy visible lines, raising Invalid for invalid fence boundaries."""
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        if re.match(r'^ {4,}(`{3,}|~{3,})', line):
            raise Invalid()
        match = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if match:
            marker, suffix = match.groups()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not suffix.strip():
                fence = None
            continue
        if fence is None:
            out.append(line)
    if fence:
        raise Invalid()
    return out


def section(lines: list[str], name: str, *, marked: bool = False) -> list[str]:
    """Return nonblank lines in one required verify section or raise Invalid."""
    heading = r'^ {0,3}#{1,2}[ \t]' if marked else r'^#{1,2}\s'
    found = [i for i, line in enumerate(lines)
             if line.strip() == '## ' + name and (not marked or re.match(heading, line))]
    if len(found) != 1:
        raise Invalid()
    start = found[0] + 1
    end = next((i for i in range(start, len(lines)) if re.match(heading, lines[i])), len(lines))
    values = [x for x in lines[start:end] if x.strip()]
    if marked and any(re.match(r'^(?: {4}| {0,3}\t)', x) for x in values):
        raise KnownContract('verify_visible_sections')
    return [x.strip() for x in values]


def nonempty(value: object) -> TypeGuard[str]:
    """Recognize nonblank evidence fields without blocking verdict words."""
    return isinstance(value, str) and bool(value.strip()) and not re.search(r'\b(?:fail(?:ed)?|not verified|blocked|pending)\b', value, re.I)


# A lexical prefix only selects the Markdown parser. That parser still decides
# visibility, valid syntax, duplicates and version. Ordinary prose is standalone.
TASK_PREFIX = re.compile(rb'^ {0,3}Bridge[ \t]+task[ \t]+contract[ \t]*:', re.I)
# Keep the standalone legacy guard aligned with task_dag's inline-link exception.
LEGACY_TASK_ITEM = re.compile(r'^\s*-\s*(?=\[)')
TASK_DOC_LINK = re.compile(
    r'\[(?![ xX~]?\])[^\]\r\n]+\]'
    r'(?:\[[^\[\]\r\n]*\]|\((?:<[^<>\r\n]+>|[^ \t<>]+)'
    r"""(?:[ \t]+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\((?:\\.|[^)\\])*\)))?\))"""
)
RULE_PREFIX = re.compile(rb'^ {0,3}(?:Bridge[ \t]+rule[ \t]+contract|(?:[-+*][ \t]+)?Rule[ \t]+(?:scenario|readiness))[ \t]*:', re.I)


def has_prefix(data: bytes, pattern: re.Pattern[bytes]) -> bool:
    """Scan byte lines for a candidate marker before full Markdown validation."""
    for line in data.removeprefix(b'\xef\xbb\xbf').replace(b'\r', b'\n').split(b'\n'):
        # A complete inline comment can separate tokens but never join them.
        if b'<!--' in line:
            parts: list[bytes] = []
            start = 0
            while (pos := line.find(b'<!--', start)) >= 0:
                end = line.find(b'-->', pos + 4)
                if end < 0:
                    break
                parts.extend((line[start:pos], b' '))
                start = end + 3
            line = b''.join((*parts, line[start:]))
        if pattern.match(line):
            return True
    return False


def contract_inputs(plan_bytes: bytes, tasks_bytes: bytes, *, required: bool = False,
                    require_skills: bool = False) -> MarkedPlan | None:
    """Return decoded marked plan text, task contracts, and task checkboxes.

    Without an active marker, return None for a legacy plan or raise
    InvalidContract when required=True (planning). A marked plan or task index
    that fails contract validation raises InvalidContract rather than falling
    back to legacy parsing.
    """
    plan_probe = has_prefix(plan_bytes, TASK_PREFIX)
    if not plan_probe and not has_prefix(tasks_bytes, TASK_PREFIX):
        if required:
            raise KnownContract('marker_required')
        return None
    from task_dag import (ContractError, GraphDiagnostic, MarkupError, TaskDiagnostic, decode_artifact,
                          marked_contract, read_contract, task_contract_version, validate_index_marker)

    try:
        probe_text = decode_artifact(plan_bytes, errors='replace')
        if task_contract_version(probe_text) is None:
            if required or require_skills:
                raise KnownContract('marker_required')
            validate_index_marker(decode_artifact(tasks_bytes, errors='replace'), portable=False)
            if plan_probe:
                marked_contract(probe_text)
            return None
        plan_text = decode_artifact(plan_bytes)
        plan, checkboxes, _ = read_contract(plan_text, decode_artifact(tasks_bytes), require_skills=require_skills)
        return plan_text, plan, checkboxes
    except MarkupError as error:
        raise InvalidMarkup(error.artifact, error.line, error.kind) from error
    except TaskDiagnostic as error:
        raise InvalidTaskDiagnostic(error.kind, error.task, error.field_name, error.line, error.related) from error
    except GraphDiagnostic as error:
        raise InvalidGraphDiagnostic(error.kind, error.ids, error.artifact, error.line, error.related) from error
    except ContractError as error:
        raise InvalidContract(str(error)) from error


def auxiliary_file_link(root: Path, parent: str, parent_fd: int, name: str) -> bool:
    """Classify metadata inside root without opening the link or reading its target."""
    target = root / parent / os.readlink(name, dir_fd=parent_fd)
    if not target.is_relative_to(root):
        return False
    parts = target.relative_to(root).parts
    if not parts or parts[-1] == '..' or len(parts) > 128:
        return False
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    stack = [os.open(root, flags)]
    try:
        for part in parts[:-1]:
            if part == '..':
                if len(stack) == 1:
                    return False
                os.close(stack.pop())
            else:
                stack.append(os.open(part, flags, dir_fd=stack[-1]))
        mode = os.stat(parts[-1], dir_fd=stack[-1], follow_symlinks=False).st_mode
        return stat.S_ISREG(mode)
    except FileNotFoundError:
        # A dangling auxiliary link, like an absent diagram, has no spec subtree.
        return True
    finally:
        for fd in reversed(stack):
            os.close(fd)


def visit_specs(root: Path, prefix: str, visit: Callable[[str], None], *,
                claims: set[str] | None = None, dir_stamps: ReadStamps | None = None) -> None:
    """Visit spec paths without following links; optionally limit discovery to claim overlaps."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    entries = 0
    claim_ancestors: set[str] = set()
    if claims is not None:
        from task_dag import path_prefixes
        claim_ancestors = {parent for claim in claims for parent in path_prefixes(claim)}

    def walk(fd: int, path: str, depth: int, selected: bool) -> None:
        nonlocal entries
        before = file_stamp(os.fstat(fd)) if dir_stamps is not None else None
        with os.scandir(fd) as children:
            for child in children:
                entries += 1
                if entries > 8192 or depth > 32:
                    raise KnownContract('specs_search_limit')
                name = path + '/' + child.name
                selected_child = selected or (claims is not None and name in claims)
                if not selected_child and name not in claim_ancestors:
                    continue
                if child.is_symlink():
                    if claims is not None:
                        if child.name == 'spec.md':
                            visit(name)
                        continue
                    if child.name != 'spec.md' and auxiliary_file_link(root, path, fd, child.name):
                        continue
                    raise KnownContract('specs_linked')
                if child.is_dir(follow_symlinks=False):
                    sub = os.open(child.name, flags, dir_fd=fd)
                    try:
                        walk(sub, name, depth + 1, selected_child)
                    finally:
                        os.close(sub)
                elif child.name == 'spec.md':
                    visit(name)
        if dir_stamps is not None:
            after = file_stamp(os.fstat(fd))
            if before != after:
                raise CoverageNotQualified([], [('inventory_unverified', None)], set())
            dir_stamps[(root, path)] = after

    fd = os.open(root, flags)
    path = prefix + 'specs'
    try:
        for part in path.split('/'):
            if part in ('', '.', '..'):
                raise Invalid()
            try:
                sub = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if claims is not None:
                    return
                raise KnownContract('specs_missing') from None
            os.close(fd)
            fd = sub
        walk(fd, path, 0, claims is None or path in claims)
    finally:
        os.close(fd)


def spec_inputs(root: Path, prefix: str, *, stamps: ReadStamps | None = None) -> dict[str, bytes]:
    """Read the bounded content of the delta specs."""
    result: dict[str, bytes] = {}
    size = 0

    def read(path: str) -> None:
        nonlocal size
        data = safe_read(root, path, stamps=stamps)
        size += len(data)
        if len(result) >= 512 or size > 32 * 1024 * 1024:
            raise KnownContract('specs_input_limit')
        result[path] = data

    visit_specs(root, prefix, read)
    if not result:
        raise KnownContract('specs_missing')
    return result


def check_spec_set(root: Path, prefix: str, expected: Collection[str]) -> ReadStamps:
    """Re-enumerate only the same bounded specs tree and reject membership drift."""
    observed: set[str] = set()
    directories: ReadStamps = {}

    def record(path: str) -> None:
        if len(observed) >= 512:
            raise CoverageNotQualified([], [('inventory_unverified', None)], set())
        observed.add(path)

    visit_specs(root, prefix, record, dir_stamps=directories)
    if observed != set(expected):
        raise CoverageNotQualified([], [('inventory_unverified', None)], set())
    return directories


def rule_inputs(plan: bytes, marked: MarkedPlan | None, specs: Mapping[str, bytes],
                load: Callable[[str], bytes], *, change: Path, repo: Path | str | None,
                spec_prefix: str = '', resolved_specs: dict[str, bytes] | None = None,
                stamps: ReadStamps | None = None) -> Policy | None:
    """Resolve v2 traces and opted-in rules without changing historical activation."""
    rule_candidate = has_prefix(plan, RULE_PREFIX)
    if marked is None and not rule_candidate:
        return None
    from task_dag import ContractError, MarkupError, task_contract_version
    from rule_contract import DecisionError, DuplicateRuleError, RuleDiagnostic, ScenarioIdError, plan_marker, validate
    try:
        portable = marked is not None and task_contract_version(marked[0]) == 2
        if not portable and (not rule_candidate or not plan_marker(plan)):
            return None
        if marked is None:
            raise KnownContract('rule_needs_task_contract')
        if not spec_prefix:
            specs = spec_inputs(change, '', stamps=stamps)
        if resolved_specs is not None:
            resolved_specs.update(specs)
        baseline_prefix = None
        if repo is not None and change.parent.name == 'changes' and change.parent.parent.name == 'openspec':
            repo_root = Path(repo).absolute()
            if change.parent.parent.is_relative_to(repo_root):
                baseline_prefix = change.parent.parent.relative_to(repo_root).as_posix() + '/'
        text, tasks, checkboxes = marked
        policy = validate(text, checkboxes, specs, load, spec_prefix=spec_prefix, baseline_prefix=baseline_prefix)
        if any(tasks[task_id].characterization for task_id in policy.links):
            raise KnownContract('rule_requires_red_green')
        return policy
    except MarkupError as error:
        raise InvalidMarkup(error.artifact, error.line, error.kind) from error
    except ScenarioIdError as error:
        raise InvalidScenario(error.reason, error.line) from error
    except DecisionError as error:
        raise InvalidDecision(error.line) from error
    except DuplicateRuleError as error:
        raise InvalidDuplicateRule(error.rule, error.line) from error
    except RuleDiagnostic as error:
        raise InvalidRuleDiagnostic(error.kind, error.first, error.second, error.task) from error
    except ContractError as error:
        raise InvalidContract(str(error)) from error


def rule_loader(repo: Path | str | None, change: Path, external: dict[str, bytes],
                manifest_data: Mapping[str, bytes] | None = None,
                *, stamps: ReadStamps | None = None) -> Callable[[str], bytes]:
    """Build a bounded reader for rule sources outside the consuming change.

    Defer repository validation until the first reference. Bind the bytes read
    to external; use manifest data when the reference names a manifest entry.
    """
    total = 0
    root: Path | None = None

    def load(path: str) -> bytes:
        nonlocal total, root
        if repo is None:
            raise KnownContract('reference_repo_required')
        if root is None:
            root = Path(repo).absolute()
            if (root.resolve(strict=True) != root or root == change or not change.is_relative_to(root)
                    or Path(git(root, 'rev-parse', '--show-toplevel')) != root):
                raise KnownContract('reference_repo_invalid')
        if (root / path).is_relative_to(change):
            raise KnownContract('reference_inside_change')
        if stamps is not None and path in external:
            return external[path]
        try:
            if manifest_data is not None and path in manifest_data:
                entry = manifest_data[path]
                if entry[:1] != b'\x01':
                    raise Invalid()
                data = entry[1:]
            else:
                data = safe_read(root, path, stamps=stamps)
        except (OSError, Invalid):
            raise KnownContract('reference_unreadable') from None
        total += len(data)
        if len(external) >= 64 or total > 16 * 1024 * 1024:
            raise KnownContract('reference_limit')
        external[path] = data
        return data
    return load


def check_planning_canonical_claims(root: Path, relative: str, scope: CoverageScope,
                                    *, specs_resolved: bool) -> None:
    """Protect implicit inputs without treating them as already read or granting binding."""
    from task_dag import path_prefixes

    claims = {path for path, _ in scope.outputs} | {path for path, _ in scope.exclusions}
    claim_ancestors = {prefix for path in claims for prefix in path_prefixes(path)}
    required = {relative + '/' + name for name in REQUIRED_ARTIFACTS}
    if (required & (claims | claim_ancestors)
            or any(claims.intersection(path_prefixes(path)) for path in required)):
        raise InvalidContract()
    if specs_resolved:
        return
    prefix = relative + '/'
    specs_path = prefix + 'specs'
    spec_claims = {path[len(prefix):] for path in claims
                   if path == specs_path or path.startswith(specs_path + '/')}
    if spec_claims:
        def reject(_: str) -> None:
            raise InvalidContract()

        visit_specs(root, '', reject, claims=spec_claims)


def planning(change: str, repo: str | None, require_coverage: bool = False,
             capture: list[ProjectionCapture] | None = None, require_skills: bool = False) -> GuardReport:
    """Validate planning structure without requiring a candidate manifest."""
    root = Path(change).absolute()
    if root.resolve(strict=True) != root:
        raise Invalid()
    stamps: ReadStamps = {}
    plan = safe_read(root, 'plan.md', stamps=stamps)
    tasks_bytes = safe_read(root, 'tasks.md', stamps=stamps)
    marked = contract_inputs(plan, tasks_bytes, required=True, require_skills=require_skills)
    if marked is not None:
        characterization_tasks(marked[1])
    coverage: dict[str, str] | None = None
    coverage_requested = require_coverage
    if marked is not None and b'Candidate coverage' in plan and not coverage_requested:
        from candidate_coverage import has_coverage_section
        coverage_requested = has_coverage_section(marked[0])
    if coverage_requested and repo is not None:
        from candidate_coverage import InventoryUncertain, assert_local_repository
        try:
            assert_local_repository(Path(repo).absolute())
        except InventoryUncertain:
            raise CoverageNotQualified([], [('repository_not_local', None)], set()) from None
    external: dict[str, bytes] = {}
    resolved_specs: dict[str, bytes] = {}
    policy = rule_inputs(plan, marked, {}, rule_loader(repo, root, external, stamps=stamps),
                         change=root, repo=repo, resolved_specs=resolved_specs,
                         stamps=stamps)
    if coverage_requested:
        from candidate_coverage import parse_scope, requested_inputs
        if marked is None:
            raise InvalidContract()
        requested = requested_inputs(marked[0])
        bound_inputs: set[str] = set(external)
        relative: str | None = None
        if repo is not None:
            repo_root = Path(repo).absolute()
            if root.is_relative_to(repo_root):
                relative = root.relative_to(repo_root).as_posix()
                bound_inputs.update(relative + '/' + name for name in ('plan.md', 'tasks.md'))
                bound_inputs.update(relative + '/' + path for path in resolved_specs)
                for name in REQUIRED_ARTIFACTS:
                    path = relative + '/' + name
                    if path not in requested:
                        continue
                    try:
                        data = (plan if name == 'plan.md' else tasks_bytes if name == 'tasks.md'
                                else safe_read(root, name, stamps=stamps))
                    except OSError:
                        continue
                    if data.strip():
                        bound_inputs.add(path)
                if any(path.startswith(relative + '/specs/') for path in requested):
                    if not resolved_specs:
                        resolved_specs = spec_inputs(root, '', stamps=stamps)
                    bound_inputs.update(relative + '/' + path for path in resolved_specs)
        scope = parse_scope(marked[0], marked[1], bound_inputs=bound_inputs)
        if scope is None:
            raise InvalidContract()
        if relative is not None:
            check_planning_canonical_claims(root, relative, scope, specs_resolved=bool(resolved_specs))
        coverage = {'state': 'planned'}
        check_read_stamps(stamps)
    directories = check_spec_set(root, '', resolved_specs) if resolved_specs else {}
    check_read_stamps(stamps)
    check_directory_stamps(directories)
    if marked is None:
        raise InvalidContract()
    sources = {'change:' + path: data for path, data in resolved_specs.items()}
    sources.update({'repo:' + path: data for path, data in external.items()})
    projection = projection_receipt('planning', plan, tasks_bytes, marked, sources,
                                    list(policy.blocked) if policy else [], (str(root),))
    if capture is not None:
        capture.append(projection)
    return {'status': 'ok', 'notice': 'structure only; not execution, authorization or acceptance',
            'projection_mode': 'marked', 'projection_snapshot': projection['snapshot'],
            **({'coverage': coverage} if coverage is not None else {}),
            **(policy.result() if policy else {})}


def marked_verify_lines(plan_text: str, report_bytes: bytes) -> list[str]:
    """Reject unfinished marked plan steps and return visible verify report lines."""
    from task_dag import ContractError, MarkupError, contract_lines, decode_artifact, pending_checkbox

    try:
        for number, line in contract_lines(plan_text):
            if pending_checkbox(line):
                raise InvalidMarkup('plan.md', number, 'pending_plan')
        report = decode_artifact(report_bytes)
        return [line for _, line in contract_lines(report, 'verify.md')]
    except MarkupError as error:
        raise InvalidMarkup(error.artifact, error.line, error.kind) from error
    except ContractError as error:
        raise InvalidContract(str(error)) from error


def read_json(raw: bytes | str) -> object:
    """Contain the untyped decoder result until each consumer validates its shape."""
    return cast(object, json.loads(raw))


def json_fields(value: object) -> dict[str, object]:
    """Narrow a parsed JSON object; contents remain unvalidated."""
    if not isinstance(value, dict):
        raise Invalid()
    fields = cast(dict[object, object], value)
    if not all(isinstance(key, str) for key in fields):
        raise Invalid()
    return cast(dict[str, object], fields)


def json_items(value: object) -> Sequence[object]:
    """Narrow a parsed JSON array without making claims about item types."""
    if not isinstance(value, list):
        raise Invalid()
    return cast(Sequence[object], value)


def manifest_paths(raw: bytes) -> dict[str, Literal['present', 'absent']]:
    """Parse manifest JSON into unique paths and their required final states.

    Malformed JSON raises ValueError. An invalid manifest shape, entry count,
    path type, duplicate path, or state raises Invalid. The caller checks path
    safety and filesystem state.
    """
    manifest = json_fields(read_json(raw))
    if set(manifest) != {'paths'}:
        raise Invalid()
    entries = json_items(manifest['paths'])
    if not entries or len(entries) > 512:
        raise Invalid()
    paths: dict[str, Literal['present', 'absent']] = {}
    for entry in entries:
        fields = json_fields(entry)
        if set(fields) != {'path', 'state'}:
            raise Invalid()
        path, state = fields['path'], fields['state']
        if not isinstance(path, str) or path in paths:
            raise Invalid()
        if state == 'present':
            paths[path] = 'present'
        elif state == 'absent':
            paths[path] = 'absent'
        else:
            raise Invalid()
    return paths


LEGACY_RUN = re.compile(r'ran ([0-9]+) tests?(?: in [0-9]+(?:\.[0-9]+)?s)?(?:[:,]\s*(.*))?', re.I)
LEGACY_RESULT = re.compile(r'(?:unittest reported )?(ok|failed)(?:\s*\(([^()]*)\))?', re.I)
PYTEST_FRAME = re.compile(r'={3,}\s+(.+?)\s+={3,}')
PYTEST_TIMED = re.compile(r'(.+?) in [0-9]+(?:\.[0-9]+)?s(?: \([0-9]+:[0-9]{2}:[0-9]{2}\))?', re.I)
PYTEST_NO_RUN = re.compile(r'no tests (?:ran|collected)', re.I)
PYTEST_COLLECTION_CATEGORIES = r'selected|deselected|errors?|skipped'
PYTEST_COLLECTION = re.compile(
    rf'(?:collected (?P<items>[0-9]+) items?(?P<tallies>(?: / [0-9]+ (?:{PYTEST_COLLECTION_CATEGORIES}))*)'
    r'|(?P<total>[0-9]+) tests? collected)', re.I,
)
PYTEST_COLLECTION_TALLY = re.compile(rf' / ([0-9]+) ({PYTEST_COLLECTION_CATEGORIES})', re.I)
LEGACY_TEST_RESULTS = r'passed|errors?|fail(?:ed|ures?)?|skipped|xfailed|xpassed|expected failures?|unexpected successes?'
LEGACY_TALLY = re.compile(
    rf'(?:([0-9]+|zero) ({LEGACY_TEST_RESULTS}|warnings?|deselected)'
    rf'|({LEGACY_TEST_RESULTS})=([0-9]+))', re.I,
)
LEGACY_EXIT = re.compile(r'(?:(?:the )?(?:runner|test run) )?'
                         r'exit(?:ed with)?(?: status| code)?[ :=]+(-?[0-9]+)', re.I)
LEGACY_STOP = re.compile(
    r'(?:(?:the )?(?:tests?|test run|suite|execution|runner|run) (?:was |were )?)?'
    r'(?:skip(?:ped)?|did not complete|not (?:verified|run|completed?)|'
    r'incomplete|unfinished|interrupted|aborted|timed out|timeout|blocked|pending)(?:\b.*)?', re.I,
)
LEGACY_ERROR = re.compile(r'(?:(?:test(?:s| run)?|suite|runner) )?errors?(?::.*)?', re.I)
LEGACY_STATUS = re.compile(r'(?:(?:the )?(?:test(?:s| run)?|suite|run) )?'
                           r'(passed|fail|failed|failure)(?::.*| (?:with|before|after|due to) .*)?', re.I)
LEGACY_ASSERTION = re.compile(r'(?:expected assertion(?:\b.*)?|assertion(?:error| failed)\s*:\s*\S.*|'
                              r'expected .+?(?:, (?:got|received)| but (?:got|was))\s+\S.*)', re.I)


def legacy_counts(summary: str, *, framed: bool) -> list[tuple[str, int]]:
    """Read result fields from a runner frame or an entirely recognized list."""
    values: list[tuple[str, int]] = []
    for raw_entry in summary.split(','):
        entry = raw_entry.strip()
        if exit_result := LEGACY_EXIT.fullmatch(entry):
            values.append(('exit', int(exit_result[1])))
        elif tally := LEGACY_TALLY.fullmatch(entry):
            raw_count, kind = (tally[1], tally[2]) if tally[1] else (tally[4], tally[3])
            count = 0 if raw_count.lower() == 'zero' else int(raw_count)
            category = kind.lower()
            category = {'fail': 'failed', 'failure': 'failed', 'failures': 'failed', 'errors': 'error',
                        'warnings': 'warning', 'expected failures': 'expected failure',
                        'unexpected successes': 'unexpected success'}.get(category, category)
            values.append((category, count))
        elif not framed:
            return []
    return values


def pytest_summary_body(summary: str) -> tuple[str, bool, bool]:
    """Return the body and whether it had pytest separators or a duration suffix.

    The decorations alone say nothing about whether the body reports execution.
    """
    frame = PYTEST_FRAME.fullmatch(summary)
    body = frame[1] if frame else summary
    timed = PYTEST_TIMED.fullmatch(body)
    return timed[1] if timed else body, frame is not None, timed is not None


def legacy_observation(details: str, *, passed: bool) -> None:
    """Reconcile one reported run, raising Invalid for contradictory evidence.

    Collection bounds, but does not establish, execution. An explicit all-pass
    tally cannot support an expected failure. Unrecognized prose is not evidence
    of execution.
    """
    assertion = False
    unittest_result = False
    reports: dict[str, int] = {}

    def record(field: str, count: int) -> None:
        if reports.setdefault(field, count) != count:
            raise Invalid()

    for raw_line in details.splitlines():
        for raw_clause in raw_line.split(';'):
            clause = raw_clause.strip()
            # R1's inline spelling remains readable. A recognized runner report
            # is still a runner report even inside that legacy assertion clause.
            if clause.lower().startswith('asserted '):
                clause = clause[len('asserted '):].lstrip()
            elif clause.lower() == 'asserted':
                raise Invalid()
            if LEGACY_STOP.fullmatch(clause) or LEGACY_ERROR.fullmatch(clause):
                raise Invalid()
            if status := LEGACY_STATUS.fullmatch(clause):
                if (status[1].lower() == 'passed') != passed:
                    raise Invalid()
            if passed and clause.lower() in ('expected failure observed', 'traceback (most recent call last):'):
                raise Invalid()
            if LEGACY_ASSERTION.fullmatch(clause):
                if passed:
                    raise Invalid()
                assertion = True
                continue
            summary = clause
            unittest_report = False
            if run := LEGACY_RUN.fullmatch(clause):
                record('tests', int(run[1]))
                summary = run[2] or ''
                unittest_report = True
            if result := LEGACY_RESULT.fullmatch(summary):
                if (result[1].lower() == 'ok') != passed:
                    raise Invalid()
                summary = result[2] or ''
                unittest_report = True
                unittest_result = True
            body, framed, timed = pytest_summary_body(summary)
            if PYTEST_NO_RUN.fullmatch(body) or ((framed or timed) and LEGACY_STATUS.fullmatch(body)):
                record('tests', 0)
                continue
            if collection := PYTEST_COLLECTION.fullmatch(body):
                record('collected', int(collection['items'] or collection['total']))
                for tally in PYTEST_COLLECTION_TALLY.finditer(collection['tallies'] or ''):
                    count, kind = int(tally[1]), tally[2].lower()
                    if kind in {'error', 'errors', 'skipped'}:
                        if count:
                            raise Invalid()
                    else:
                        record(kind, count)
                continue
            counts = legacy_counts(body, framed=unittest_report or framed)
            for field, count in counts:
                record(field, count)
            fields = dict(counts)
            if counts and not unittest_report and (
                    framed or timed or fields.keys() & {'passed', 'failed', 'warning', 'deselected'}):
                record('tests', sum(fields.get(field, 0) for field in ('passed', 'failed', 'error', 'skipped')))

    tests, successes, failures = reports.get('tests'), reports.get('passed'), reports.get('failed')
    exit_code = reports.get('exit')
    if (collected := reports.get('collected')) is not None:
        deselected = reports.get('deselected')
        available = collected - (deselected or 0)
        selected = reports.get('selected', available)
        observed = tests if tests is not None else (successes or 0) + (failures or 0)
        if not (0 < observed <= selected <= available) or (deselected is not None and selected != available):
            raise Invalid()
        if not (successes or failures or unittest_result):
            raise Invalid()
    if tests == 0 or any(reports.get(field) for field in (
            'error', 'skipped', 'xfailed', 'xpassed', 'expected failure', 'unexpected success')):
        raise Invalid()
    if exit_code is not None and (exit_code < 0 or (exit_code == 0) != passed):
        raise Invalid()
    if passed:
        if failures or successes == 0 or (tests is not None and successes is not None and successes != tests):
            raise Invalid()
        return
    if not assertion or failures == 0 or (successes is not None and failures is None):
        raise Invalid()
    if tests is not None and ((successes is not None and successes >= tests)
                              or (failures is not None and failures > tests)
                              or (successes is not None and failures is not None and successes + failures != tests)):
        raise Invalid()


def execution_count(fields: Mapping[str, object], key: str) -> int:
    """Read a nonnegative JSON integer, excluding booleans."""
    value = fields[key]
    if type(value) is not int or value < 0:
        raise Invalid()
    return value


def structured_observation(value: object, *, passed: bool) -> None:
    """Validate the recorded completion, counts and expected assertion consistently."""
    fields = json_fields(value)
    required = {'state', 'tests', 'passed', 'failed', 'errors', 'skipped', 'exit_code'}
    if not passed:
        required.add('assertion')
    if set(fields) != required or fields['state'] != 'completed':
        raise Invalid()
    tests = execution_count(fields, 'tests')
    successes = execution_count(fields, 'passed')
    failures = execution_count(fields, 'failed')
    exit_code = execution_count(fields, 'exit_code')
    if (not tests or execution_count(fields, 'skipped') or execution_count(fields, 'errors')
            or successes + failures != tests):
        raise Invalid()
    if passed:
        if failures or exit_code:
            raise Invalid()
        return
    if failures != 1 or not exit_code:
        raise Invalid()
    assertion = json_fields(fields['assertion'])
    if set(assertion) != {'expected', 'actual'}:
        raise Invalid()
    expected, actual = assertion['expected'], assertion['actual']
    if (not isinstance(expected, str) or not isinstance(actual, str)
            or not expected.strip() or not actual.strip() or expected.strip() == actual.strip()):
        raise Invalid()


def test_observation(value: object, outcome: Literal['expected_failure', 'passed']) -> str:
    """Check observation shape and return the recorded command without executing it."""
    item = json_fields(value)
    command = item.get('command')
    if not nonempty(command) or item.get('outcome') != outcome:
        raise Invalid()
    passed = outcome == 'passed'
    if set(item) == {'command', 'outcome', 'details'}:
        details = item['details']
        if not isinstance(details, str) or not details.strip():
            raise Invalid()
        legacy_observation(details, passed=passed)
    elif set(item) in ({'command', 'outcome', 'execution'}, {'command', 'outcome', 'execution', 'observation'}):
        if 'observation' in item:
            observation = item['observation']
            if not isinstance(observation, str) or not observation.strip():
                raise Invalid()
        structured_observation(item['execution'], passed=passed)
    else:
        raise Invalid()
    return command


def characterization_tasks(plan: TaskPlan, paths: Mapping[str, str] | None = None,
                           readonly: Collection[str] = ()) -> set[str]:
    """Validate exclusive characterization claims; bind them to a manifest when supplied."""
    from task_dag import path_prefixes

    selected = {task_id for task_id, task in plan.items() if task.characterization}
    if not selected:
        return selected
    claims: dict[str, list[str]] = {}
    exclusive: dict[str, str] = {}

    def overlap(path: str, task: str, other_path: str, other: str) -> ClaimCollision:
        return ClaimCollision(task, other)

    for task_id in sorted(plan):
        for path in plan[task_id].writes:
            claims.setdefault(path, []).append(task_id)
            if task_id in selected:
                exclusive.setdefault(path, task_id)
    for path, owners in claims.items():
        exclusive_owner = exclusive.get(path)
        if exclusive_owner is not None and len(owners) > 1:
            other = next(owner for owner in owners if owner != exclusive_owner)
            raise overlap(path, exclusive_owner, path, other)
        for prefix in path_prefixes(path):
            if prefix in exclusive:
                raise overlap(prefix, exclusive[prefix], path, owners[0])
            if exclusive_owner is not None and prefix in claims:
                raise overlap(path, exclusive_owner, prefix, claims[prefix][0])
    if paths is not None:
        if not paths.keys() <= (claims.keys() | set(readonly)):
            raise KnownContract('characterization_manifest')
        for path, task_id in exclusive.items():
            if paths.get(path) != 'present':
                raise KnownContract('characterization_present')
    return selected


def verify_evidence(raw: bytes, candidate: str, base: str, ids: list[str],
                    policy: Policy | None, characterizations: set[str]) -> None:
    """Bind each task's typed observations, checks and review to the candidate."""
    evidence = json_fields(read_json(raw))
    if set(evidence) != {'candidate', 'tasks', 'structural', 'review', 'unresolved'}:
        raise Invalid()
    check_reviewed_digest(evidence['candidate'], candidate)
    if evidence['unresolved'] != []:
        raise Invalid()
    records = json_items(evidence['tasks'])
    if len(records) != len(ids):
        raise Invalid()
    recorded_ids: list[str] = []
    for value in records:
        record = json_fields(value)
        task_id = record.get('id')
        if not isinstance(task_id, str) or task_id != record.get('plan'):
            raise Invalid()
        recorded_ids.append(task_id)
        if task_id in characterizations:
            if set(record) != {'id', 'plan', 'characterization'}:
                raise Invalid()
            proof = json_fields(record['characterization'])
            if set(proof) != {'base', 'baseline', 'candidate'} or proof['base'] != base:
                raise Invalid()
            if test_observation(proof['baseline'], 'passed') != test_observation(proof['candidate'], 'passed'):
                raise Invalid()
            continue
        extra: set[str] = set()
        if policy:
            from rule_contract import RuleDiagnostic
            from task_dag import ContractError
            try:
                extra = policy.evidence(record)
            except RuleDiagnostic as error:
                raise InvalidRuleDiagnostic(error.kind, error.first, error.second, error.task) from error
            except ContractError as error:
                raise InvalidContract(str(error)) from error
        if set(record) != {'id', 'plan', 'red', 'green'} | extra:
            raise Invalid()
        test_observation(record['red'], 'expected_failure')
        test_observation(record['green'], 'passed')
    if sorted(recorded_ids) != sorted(ids):
        raise Invalid()
    structural = json_fields(evidence['structural'])
    if set(structural) != {'command', 'result'} or not nonempty(structural['command']) or structural['result'] != 'pass':
        raise Invalid()
    review = json_fields(evidence['review'])
    review_fields = {'reviewer', 'status', 'candidate'}
    if characterizations:
        review_fields.add('characterization_tasks')
    if (set(review) != review_fields or not nonempty(review['reviewer'])
            or review['status'] != 'pass'):
        raise Invalid()
    check_reviewed_digest(review['candidate'], candidate)
    if characterizations:
        reviewed = json_items(review['characterization_tasks'])
        if (len(reviewed) != len(characterizations)
                or {task_id for task_id in reviewed if isinstance(task_id, str)} != characterizations):
            raise Invalid()


def check_reviewed_digest(value: object, candidate: str) -> None:
    """Reject malformed digests separately from a valid but stale digest."""
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise Invalid()
    if value != candidate:
        raise StaleCandidate()


SkillPlan: TypeAlias = dict[str, dict[str, tuple[str, ...]]]
ReceiptObserver: TypeAlias = Callable[[Path, Path, str, SkillPlan], dict[tuple[str, str], str]]
PortablePhase: TypeAlias = Literal['first', 'final']
PortableApproval: TypeAlias = tuple[str, str]


class PortableTask(NamedTuple):
    task: str
    skills: tuple[tuple[str, tuple[str, ...]], ...]
    characterization: bool
    writes: tuple[str, ...]
    skill_pins: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]
    rule_scenarios: tuple[tuple[str, str], ...] = ()


class PortableContext(NamedTuple):
    """Guard-checked inputs to an embedding coordinator's portable verifier."""

    root: Path
    change: Path
    base: str
    revision: str
    candidate: str
    manifest_sha256: str
    tasks: tuple[PortableTask, ...]
    verification_sha256: tuple[str, str]
    retrospective_sha256: str | None
    portable_required: bool
    phase: PortablePhase | None
    manifest: tuple[tuple[str, Literal['present', 'absent']], ...]
    disposition_paths: tuple[str, ...]


class PortableFirstPass(NamedTuple):
    """Provisional G28 result. Carry only through trusted coordinator state."""

    context: PortableContext
    preparation_sha256: str
    call_id: str


PortableVerifier: TypeAlias = Callable[[PortableContext], PortableApproval]
PORTABLE_CHECKS = frozenset({
    'candidate', 'candidate_artifacts', 'preflight', 'dispositions', 'assignment', 'independence',
    'role_coverage', 'verifier_assignment', 'skill', 'skill_declaration', 'skill_pin', 'none_rationale',
    'replay', 'order', 'unexpected_completion', 'incomplete_command', 'correlation', 'command', 'result',
    'unexpected_events', 'test_proof', 'test_command', 'test_edits', 'test_scope', 'characterization',
    'wrong_role_test', 'first_proof', 'portable_phase',
    'external_scope', 'external_rules', 'external_grant', 'external_mixed', 'wrong_role_external',
} | {
    f'{prefix}_{kind}' for prefix in ('missing', 'unsupported') for kind in (
        'preflight', 'assignment', 'delivery', 'load', 'invoke', 'exercise', 'test_edit', 'red',
        'production_edit', 'green', 'baseline', 'characterization', 'result', 'freeze', 'verify',
        'retrospective', 'reverify', 'external_approval', 'external_action', 'external_readback',
    )
})


def portable_skill_pins(plan: SkillPlan) -> dict[str, str]:
    """Bind the approved local registry and matching document bytes on each read."""
    from skill_contract import library_root, read_local, registry, validate

    keys = {key for roles in plan.values() for skills in roles.values() for key in skills}
    if not keys:
        return {}
    try:
        rows = registry()
        root = library_root()
        validate(plan)
        for roles in plan.values():
            if any(role not in rows[key][1] for role, skills in roles.items() for key in skills):
                raise KnownContract('skill_pin')
        pins = {key: hashlib.sha256(read_local((
            *root, 'skills', *key.removeprefix('global:').split('/'), 'SKILL.md',
        ))).hexdigest() for key in keys}
        if any(pin != rows[key][0] for key, pin in pins.items()):
            raise KnownContract('skill_pin')
        if registry() != rows or library_root() != root:
            raise KnownContract('skill_pin')
        return pins
    except (OSError, ValueError, KeyError, RuntimeError):
        raise KnownContract('skill_pin') from None


def check_receipts(observer: ReceiptObserver | None, root: Path, change: Path,
                   candidate: str, plan: SkillPlan) -> None:
    """Keep the v1 digest callback for legacy checks, not portable proof."""
    if observer is None or any(not roles['executor'] or not roles['reviewer'] for roles in plan.values()):
        raise KnownContract('skill_receipts')
    required = {(task, role) for task, roles in plan.items() for role, keys in roles.items() if keys}
    try:
        observed = observer(root, change, candidate, {task: roles.copy() for task, roles in plan.items()})
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        raise KnownContract('skill_receipts') from None
    if (type(observed) is not dict or observed.keys() != required
            or not all(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) for value in observed.values())
            or len(set(observed.values())) != len(required)):
        raise KnownContract('skill_receipts')


def run(args: Arguments, capture: list[ProjectionCapture] | None = None, *,
        receipts: ReceiptObserver | None = None,
        portable_receipts: PortableVerifier | None = None,
        portable_phase: PortablePhase | None = None,
        portable_first_pass: PortableFirstPass | None = None) -> GuardReport:
    """Verify around trusted observation, with separate first and final phases.

    Run first with the retrospective absent. Preserve its provisional receipt
    and independently observe that exact successful call before writing the
    retrospective. Final requires that receipt and newly observed completion.
    Neither phase dispatches jobs, grants authority, or accepts CLI credentials.
    """
    if (portable_receipts is None) != (portable_phase is None):
        raise KnownContract('portable_phase')
    if portable_receipts is not None and (
            receipts is not None or args.command != 'verify' or portable_phase not in ('first', 'final')
            or (portable_phase == 'final') != (type(portable_first_pass) is PortableFirstPass)):
        raise KnownContract('portable_phase')
    if portable_first_pass is not None and portable_phase != 'final':
        raise KnownContract('portable_phase')
    requests: list[PortableContext] = []
    report = _evaluate(args, capture, requests, portable_phase=portable_phase)
    if requests:
        request = requests[0]
        approval: PortableApproval | None = None
        if portable_phase is not None or request.portable_required:
            if portable_receipts is None:
                raise KnownContract('portable_receipts')
            if (portable_phase == 'first') != (request.retrospective_sha256 is None):
                raise KnownContract('portable_phase')
            if portable_first_pass is not None and portable_first_pass.context != request._replace(
                    retrospective_sha256=None, phase='first'):
                raise KnownContract('first_proof')
            try:
                approval = portable_receipts(request)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
                reason: object = error.args[0] if len(error.args) == 1 else None
                raise KnownContract(reason if type(reason) is str and reason in PORTABLE_CHECKS
                                    else 'portable_receipts') from None
            except Exception:
                raise KnownContract('portable_receipts') from None
            if (type(approval) is not tuple or len(approval) != 2 or
                    type(approval[0]) is not str or not re.fullmatch('[0-9a-f]{64}', approval[0]) or
                    type(approval[1]) is not str or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', approval[1])):
                raise KnownContract('portable_receipts')
            if portable_first_pass is not None and approval != (
                    portable_first_pass.preparation_sha256, portable_first_pass.call_id):
                raise KnownContract('first_proof')
        else:
            check_receipts(receipts, request.root, request.change, request.candidate,
                           {task.task: dict(task.skills) for task in request.tasks})
        current: list[PortableContext] = []
        if _evaluate(args, None, current, portable_phase=portable_phase) != report or current != requests:
            raise Invalid()
        if portable_phase == 'first' and approval is not None:
            report['portable_evidence'] = 'first_pass'
            report['portable_first_pass'] = PortableFirstPass(request, *approval)
        elif portable_phase == 'final':
            report['portable_evidence'] = 'pass'
    elif portable_phase is not None:
        raise KnownContract('portable_receipts')
    return report


def _evaluate(args: Arguments, capture: list[ProjectionCapture] | None,
              requests: list[PortableContext], *, portable_phase: PortablePhase | None) -> GuardReport:
    """Read and bind one Git-backed candidate, optionally checking its evidence."""
    if args.repo is None or args.base is None:
        raise Invalid()
    root = Path(args.repo).absolute()
    if root.resolve(strict=True) != root:
        raise Invalid()
    change = Path(args.change).absolute()
    rel = change.relative_to(root).as_posix()
    if rel == '.':
        raise Invalid()
    stamps: ReadStamps = {}
    plan_probe = safe_read(root, rel + '/plan.md', stamps=stamps)
    coverage_requested = args.require_coverage
    if b'Candidate coverage' in plan_probe and not coverage_requested:
        from candidate_coverage import has_coverage_section
        from task_dag import decode_artifact
        coverage_requested = has_coverage_section(decode_artifact(plan_probe))
    if coverage_requested:
        from candidate_coverage import InventoryUncertain, assert_local_repository
        try:
            assert_local_repository(root)
        except InventoryUncertain:
            raise CoverageNotQualified([], [('repository_not_local', None)], set()) from None
    if Path(git(root, 'rev-parse', '--show-toplevel')) != root:
        raise Invalid()
    head = git(root, 'rev-parse', '--verify', 'HEAD^{commit}')
    base = git(root, 'rev-parse', '--verify', '--end-of-options', args.base + '^{commit}')
    git(root, 'merge-base', '--is-ancestor', base, head)
    required = [rel + '/' + name for name in REQUIRED_ARTIFACTS]
    manifest_path = rel + '/candidate-manifest.json'
    bind_projection = args.command == 'preflight'
    manifest_bytes = safe_read(root, manifest_path, stamps=stamps if coverage_requested or bind_projection else None)
    paths = manifest_paths(manifest_bytes)
    if any(p.startswith(rel + '/') or p == rel for p in paths):
        raise Invalid()
    specs = spec_inputs(root, rel + '/', stamps=stamps if coverage_requested or bind_projection else None)
    contents = {p: (plan_probe if p == rel + '/plan.md' else
                     safe_read(root, p, stamps=stamps if coverage_requested or bind_projection else None)) for p in required}
    contents.update(specs)
    contents[manifest_path] = manifest_bytes
    if any(not contents[p].strip() for p in required + list(specs)):
        raise Invalid()
    plan_bytes, tasks_bytes = (contents[rel + '/' + name] for name in ('plan.md', 'tasks.md'))
    if coverage_requested and plan_bytes != plan_probe:
        raise CoverageNotQualified([], [('inventory_unverified', None)], set())
    marked = contract_inputs(plan_bytes, tasks_bytes, require_skills=args.require_skills)
    external: dict[str, bytes] = {}
    policy: Policy | None = None
    if coverage_requested:
        policy = rule_inputs(plan_bytes, marked, specs, rule_loader(root, change, external, stamps=stamps),
                             change=change, repo=root, spec_prefix=rel + '/', stamps=stamps)
    coverage_binding: CoverageResult | None = None
    scope: CoverageScope | None = None
    authorized: set[str] = set()
    guard_only_modes: list[tuple[str, str]] = []
    readonly: set[str] = set()
    if b'Candidate coverage' in plan_bytes or args.require_coverage:
        from candidate_coverage import InventoryUncertain, declared_omissions, has_coverage_section, inventory_fingerprint, parse_scope
        if marked is None:
            from task_dag import decode_artifact
            if args.require_coverage or has_coverage_section(decode_artifact(plan_bytes)):
                raise InvalidContract()
        else:
            scope = parse_scope(marked[0], marked[1], bound_inputs=set(required) | set(specs) | set(external))
        if scope is None:
            if args.require_coverage:
                raise InvalidContract()
        else:
            readonly.update(scope.required_inputs)
            omissions = declared_omissions(scope, paths)
            authorized = {path for path, _ in scope.outputs} | set(scope.required_inputs)
            if set(paths) - authorized:
                raise InvalidContract()
            uncertainties: list[tuple[str, str | None]] = []
            for path in scope.required_inputs:
                try:
                    if absent(root, path):
                        omissions.append(('expected_present', path))
                except OSError:
                    uncertainties.append(('path_unavailable', path))
            if args.command != 'preflight':
                for path, state in scope.outputs:
                    try:
                        missing = absent(root, path)
                        if missing != (state == 'absent'):
                            omissions.append(('expected_' + state, path))
                    except OSError:
                        uncertainties.append(('path_unavailable', path))
            try:
                coverage_binding = inventory_fingerprint(root, base, head, scope,
                                                          retrospective_path=rel + '/retrospective.md',
                                                          planned=args.command == 'preflight')
            except InventoryUncertain:
                uncertainties.append(('inventory_unverified', None))
            if omissions or uncertainties:
                raise CoverageNotQualified(omissions, uncertainties, authorized)
            if coverage_binding is not None:
                source_hashes = dict(coverage_binding.source_digests)
                bound_sources = {path: contents[path] for path in set(required) | set(specs)}
                bound_sources.update(external)
                for path in (set(scope.guard_inputs) | (set(paths) & set(external))):
                    if path not in bound_sources or source_hashes.get(path) != hashlib.sha256(bound_sources[path]).hexdigest():
                        raise CoverageNotQualified([], [('inventory_unverified', None)], authorized)
                # These declared inputs already contribute bytes through the
                # guard, but cannot contribute mode through scoped inventory.
                for path in scope.guard_only_inputs:
                    stamp = stamps.get((root, path))
                    if stamp is None:
                        raise CoverageNotQualified([], [('inventory_unverified', None)], authorized)
                    _, _, mode, _, _, _ = stamp
                    guard_only_modes.append((path, '100755' if mode & stat.S_IXUSR else '100644'))
    for path, state in paths.items():
        try:
            is_absent = absent(root, path)
            if args.command != 'preflight' and is_absent != (state == 'absent'):
                raise Invalid()
            contents[path] = (b'\x00' if is_absent else b'\x01' +
                              (external[path] if path in external else
                               safe_read(root, path, stamps=stamps if coverage_requested or bind_projection else None)))
        except (OSError, Invalid):
            if coverage_binding is not None:
                raise CoverageNotQualified([], [('inventory_unverified', None)], authorized) from None
            raise
    if scope is not None and coverage_binding is not None:
        from candidate_coverage import InventoryUncertain, inventory_fingerprint

        try:
            if inventory_fingerprint(root, base, head, scope, retrospective_path=rel + '/retrospective.md',
                                     planned=args.command == 'preflight') != coverage_binding:
                raise InventoryUncertain()
        except InventoryUncertain:
            raise CoverageNotQualified([], [('inventory_unverified', None)], authorized) from None
    if not coverage_requested:
        policy = rule_inputs(plan_bytes, marked, specs, rule_loader(root, change, external, contents,
                                                                    stamps=stamps if bind_projection else None),
                             change=change, repo=root, spec_prefix=rel + '/')
    for path, data in external.items():
        contents.setdefault(path, b'\x01' + data)
    if coverage_requested:
        check_read_stamps(stamps)
    if marked is not None:
        _, _, checkboxes = marked
        ids = list(checkboxes)
        marks = [checkboxes[task_id][0] for task_id in ids]
    else:
        tasklines = visible(tasks_bytes.decode())
        entries = [re.fullmatch(r'\s*-\s*\[([ xX~])\]\s+(\d+\.\d+)\s+\S.*', line)
                   for line in tasklines if (prefix := LEGACY_TASK_ITEM.match(line))
                   and not TASK_DOC_LINK.match(line, prefix.end())]
        valid_entries = [entry for entry in entries if entry is not None]
        if not entries or len(valid_entries) != len(entries):
            raise Invalid()
        ids = [x.group(2) for x in valid_entries]
        if len(ids) != len(set(ids)):
            raise Invalid()
        marks = [x.group(1).lower() for x in valid_entries]
    characterizations = characterization_tasks(marked[1], paths, readonly) if marked is not None else set[str]()
    digest = hashlib.sha256((base + '\0' + head + '\0').encode())
    for path, data in sorted(contents.items()):
        raw = path.encode()
        digest.update(len(raw).to_bytes(8, 'big') + raw + len(data).to_bytes(8, 'big') + data)
    if coverage_binding is not None:
        fingerprint = coverage_binding.fingerprint
        digest.update(b'coverage-v1\0' + len(fingerprint).to_bytes(8, 'big') + fingerprint)
    if guard_only_modes:
        encoded_modes = json.dumps(guard_only_modes, separators=(',', ':')).encode('ascii')
        digest.update(b'guard-input-modes-v1\0' + len(encoded_modes).to_bytes(8, 'big') + encoded_modes)
    candidate = digest.hexdigest()
    if args.command == 'verify':
        if policy and policy.blocked:
            raise RuleBlocked(list(policy.blocked))
        if any(mark != 'x' for mark in marks):
            raise Invalid()
        report_bytes = safe_read(root, rel + '/verify.md')
        if marked is not None:
            lines = marked_verify_lines(marked[0], report_bytes)
        else:
            plan_lines = visible(plan_bytes.decode())
            plan_ids = re.findall(r'^## Task (\d+\.\d+)(?=[:\s]|$)', '\n'.join(plan_lines), re.M)
            if sorted(plan_ids) != sorted(ids) or any(re.match(r'^\s*-\s*\[\s*[~ ]\s*\]', x) for x in plan_lines):
                raise Invalid()
            lines = visible(report_bytes.decode())
        strict_report = marked is not None
        candidate_lines = section(lines, 'Candidate', marked=strict_report)
        if len(candidate_lines) != 1:
            raise Invalid()
        check_reviewed_digest(candidate_lines[0], candidate)
        if (section(lines, 'Mandatory checks', marked=strict_report) != ['- [x] structural', '- [x] tests', '- [x] review']
                or section(lines, 'Overall Decision', marked=strict_report) != ['- [x] PASS']):
            raise Invalid()
        if any(re.search(r'\b(?:FAIL|NOT VERIFIED|BLOCKED|PENDING)\b', line, re.I) for line in lines):
            raise Invalid()
        evidence_bytes = safe_read(root, rel + '/evidence.json')
        verify_evidence(evidence_bytes, candidate, base, ids, policy, characterizations)
        if marked is not None:
            from task_dag import task_contract_version

            portable_required = task_contract_version(marked[0]) == 2 or (
                policy is not None and any(rule == 'BR-PROOF' for pairs in policy.links.values()
                                           for rule, _ in pairs))
            if portable_phase is not None or portable_required or any(task.skills for task in marked[1].values()):
                retrospective = None
                retrospective_path = rel + '/retrospective.md'
                if portable_phase is not None and not absent(root, retrospective_path):
                    retrospective_bytes = safe_read(root, retrospective_path)
                    if portable_phase == 'final' and not retrospective_bytes.strip():
                        raise KnownContract('portable_phase')
                    retrospective = hashlib.sha256(retrospective_bytes).hexdigest()
                pins = (portable_skill_pins({task_id: task.skills for task_id, task in marked[1].items()})
                        if portable_phase is not None else {})
                tasks = tuple(PortableTask(
                    task_id, tuple(sorted(task.skills.items())), task.characterization, task.writes,
                    tuple((role, tuple((key, pins[key]) for key in keys))
                          for role, keys in sorted(task.skills.items())) if portable_phase is not None else (),
                    tuple(sorted(policy.links.get(task_id, ()))) if policy is not None else (),
                ) for task_id, task in marked[1].items())
                requests.append(PortableContext(
                    root, change, base, head, candidate, hashlib.sha256(manifest_bytes).hexdigest(), tasks,
                    (hashlib.sha256(report_bytes).hexdigest(), hashlib.sha256(evidence_bytes).hexdigest()),
                    retrospective, portable_required, portable_phase, tuple(sorted(paths.items())),
                    tuple(item.path for item in scope.dispositions) if scope is not None else (),
                ))
    if coverage_requested or bind_projection:
        directories: ReadStamps = {}
        if bind_projection:
            directories = check_spec_set(root, rel + '/', specs)
        check_read_stamps(stamps)
        check_directory_stamps(directories)
    projection_fields: GuardReport = {}
    if bind_projection:
        if marked is None:
            projection_fields = {'projection_mode': 'legacy_unqualified'}
        else:
            rule_sources = dict(specs)
            rule_sources.update(external)
            projection = projection_receipt('preflight', plan_bytes, tasks_bytes, marked, rule_sources,
                                            list(policy.blocked) if policy else [], (str(change), base, head, candidate))
            if capture is not None:
                capture.append(projection)
            projection_fields = {'projection_mode': 'marked', 'projection_snapshot': projection['snapshot']}
    return {'status': 'ok', 'base': base, 'head': head, 'candidate': candidate,
            **projection_fields,
            **({'coverage': {'state': coverage_binding.state, 'base': base,
                             'paths': list(coverage_binding.paths),
                             'inventory': [{'path': path, 'kind': kind} for path, kind in scope.inventory],
                             'exclusions': [path for path, _ in scope.exclusions],
                             'exclusion_details': [
                                 {'path': path, 'reason_code': 'declared_exclusion',
                                  'reason_ref': 'plan.md#candidate-coverage',
                                  'reason_sha256': hashlib.sha256(reason.encode('utf-8')).hexdigest()}
                                 for path, reason in scope.exclusions],
                             'dispositions': [
                                 {'path': item.path, 'kind': item.kind, 'base': item.base,
                                  'evidence_id': item.evidence_id, 'before': item.before,
                                  **({'other_path': item.other_path} if item.other_path is not None else {})}
                                 for item in scope.dispositions]}}
                if scope is not None and coverage_binding is not None else {}),
            'notice': 'self-reported records are not independent proof', **(policy.result() if policy else {})}


def main() -> int:
    """Emit one JSON guard result and return zero only for an accepted check."""
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['planning', 'preflight', 'candidate', 'verify', 'project'])
    for name in ('repo', 'base', 'change'):
        parser.add_argument('--' + name, required=name == 'change')
    parser.add_argument('--require-coverage', action='store_true')
    parser.add_argument('--require-skills', action='store_true')
    parser.add_argument('--phase', choices=['planning', 'preflight'])
    parser.add_argument('--snapshot')
    parser.add_argument('--format', choices=['ascii', 'mermaid', 'json'])
    parser.add_argument('--holds-for')
    parser.add_argument('--hold', action='append', default=[])
    args = Arguments()
    parser.parse_args(namespace=args)
    project = args.command == 'project'
    if project and (args.phase is None or args.snapshot is None or args.format is None):
        parser.error('project requires --phase, --snapshot and --format')
    if not project and (args.phase is not None or args.snapshot is not None or args.format is not None or args.holds_for is not None or args.hold):
        parser.error('projection arguments require project')
    if (args.command not in ('planning', 'project') or (project and args.phase == 'preflight')) and (args.repo is None or args.base is None):
        parser.error('the following arguments are required: --repo, --base')
    try:
        captures: list[ProjectionCapture] = []
        if project:
            assert args.phase is not None
            args.command = args.phase
        result = (planning(args.change, args.repo, args.require_coverage, captures, args.require_skills)
                  if args.command == 'planning' else run(args, captures))
        if project:
            if not captures:
                raise InvalidContract()
            current = captures[0]
            snapshot = current['snapshot']['id']
            if args.snapshot != snapshot:
                raise StaleProjection()
            if args.holds_for != snapshot:
                raise IndeterminateHolds()
            from task_dag import clean_title, project_front, projection_lines, render_ascii, render_mermaid
            plan, boxes, graph = current['plan'], current['boxes'], current['graph']
            ids, children, states = graph
            projection = project_front(plan, graph, rule_blocked_tasks=current['blocked'], decision_holds=args.hold)
            if args.format == 'json':
                result = {'phase': args.phase, 'snapshot': snapshot,
                          'dependency_ready': projection.dependency_ready, 'held': projection.held,
                          'reserved': projection.reserved, 'conflicts': projection.conflicts, 'front': projection.front}
            else:
                titles = {i: clean_title(plan[i].title) or clean_title(boxes[i][1]) or 'Task' for i in ids}
                claims = projection_lines(projection)
                claims.insert(1, f"Held: {', '.join(projection.held) or 'none'}")
                claims.insert(2, f"Reserved: {', '.join(projection.reserved) or 'none'}")
                if args.format == 'ascii':
                    print(render_ascii(ids, plan, boxes, children, states, titles, claims))
                else:
                    print(render_mermaid(ids, boxes, children, states, titles) + '\n'
                          + '\n'.join('    %% ' + line for line in claims))
                return 0
    except CoverageNotQualified as error:
        print(serialize_diagnostic(coverage_diagnostic(error.omissions, error.uncertainties, error.paths)))
        return 1
    except InvalidGraphDiagnostic as error:
        from task_dag import format_graph_diagnostic
        print(serialize_diagnostic({'status': 'error', 'message': format_graph_diagnostic(error.kind, error.ids, error.artifact, error.line, error.related),
                          'code': 'invalid_input'}))
        return 1
    except InvalidTaskDiagnostic as error:
        from task_dag import format_task_diagnostic
        message = format_task_diagnostic(error.kind, error.task, error.field_name, error.line, error.related)
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except InvalidRuleDiagnostic as error:
        messages = {
            'rule_marker': 'Bridge rule contract: invalid or missing marker',
            'decision_requires_rule': 'Decision requires a Rule declaration',
            'rule_evidence': 'rule_scenarios needs one policy_test per declared pair',
            'rule_reference': 'Rule reference cannot be resolved',
            'scenario_unknown': 'Scenario is not defined for Rule',
            'scenario_missing': 'missing Rule scenario',
            'rule_missing': 'no Rule scenario covers declared Rule',
            'rule_readiness_missing': 'declare both Rule scenario and Rule readiness',
            'rule_blocked_checked': 'rule-blocked task cannot be checked',
            'rule_readiness_blocked': 'proposed or blocked rule requires Rule readiness: blocked',
            'field_section': 'requires the appropriate Requirement or task section',
            'scenario_heading': 'Scenario ID requires a Scenario heading',
            'field_requirement': 'declare field directly under Requirement',
            'field_duplicate': 'malformed or duplicate declaration',
            'scenario_requires_rule': 'Scenario ID requires Rule or Rule reference',
            'rule_decision_pair': 'use Rule and Decision together, or Rule reference alone',
            'task_rule_indent': 'use an unindented Rule scenario or Rule readiness line',
            'scenario_duplicate': 'duplicate Scenario ID',
            'scenario_format': 'expected Rule scenario: BR-id => AC-id',
            'scenario_duplicate_rule': 'duplicate Rule scenario',
            'readiness_format': 'expected one Rule readiness: ready|blocked',
            'rule_required': 'rule contract requires at least one material Rule or Rule reference',
            'trace_requirement_section': 'Trace IDs must be inside their active requirement',
            'trace_requirement_field': 'Trace requires unique Requirement IDs and one Decision ID per active requirement',
            'trace_task_section': 'Trace must be inside a task section',
            'trace_format': 'Trace must link REQ-id or DELTA-id to DEC-id',
            'trace_link': 'Trace target or decision is unknown, mismatched or repeated',
            'trace_required': 'task requires at least one Trace',
            'trace_rule_mismatch': 'Rule scenario is not owned by a traced requirement',
            'trace_rule_required': 'a traced material requirement requires its Rule scenario',
            'trace_target_orphaned': 'missing task Trace for target',
            'delta_rename_pair': 'rename requires a native FROM/TO pair',
            'delta_removal_notes': 'removal requires native Reason and Migration',
            'delta_fields': 'declare exactly one Delta ID and Decision ID per removal or rename',
            'delta_duplicate': 'duplicate Delta ID',
        }
        message = messages.get(error.kind, 'invalid contract')
        if error.kind in ('field_section', 'field_requirement', 'field_duplicate') and error.first in (
            'Rule', 'Rule reference', 'Decision', 'Scenario ID', 'Rule scenario', 'Rule readiness'
        ):
            message += ' ' + error.first
        for value in (error.first, error.second):
            if re.fullmatch(r'(?:BR|AC|REQ|DELTA|DEC)-[A-Za-z0-9][A-Za-z0-9_-]{0,95}', value):
                message += ' ' + value
        if re.fullmatch(r'[0-9]{1,12}\.[0-9]{1,12}', error.task):
            message += ' task ' + error.task
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except InvalidMarkup as error:
        reasons = {
            'escaped comment delimiter': 'escaped comment delimiter; use a fenced example',
            'comment delimiter in inline code or after an unmatched backtick run': 'comment delimiter in inline code or after an unmatched backtick run; use a fenced example',
            'comment must close on the same line': 'comment must close on the same line; use a fenced example',
            'inline code must close on the same line': 'inline code must close on the same line; use a fenced example',
            'raw_html': 'raw HTML blocks are not supported; use a fenced example',
            'indented_fence': 'indented fence opener; start examples in column 0',
            'pending_plan': 'pending plan checkbox',
            'fence_unclosed': 'unclosed fence or comment',
            'block_comment_close': 'close block comments on a separate line',
            'block_comment_unclosed': 'unclosed block comment',
        }
        artifact = error.artifact if error.artifact in ('plan.md', 'tasks.md', 'verify.md') else 'specs'
        line = error.line if 1 <= error.line <= 4 * 1024 * 1024 else 0
        message = f'{artifact}:{line}: {reasons.get(error.kind, "invalid markup")}'
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except ClaimCollision as error:
        if all(re.fullmatch(r'[0-9]{1,12}\.[0-9]{1,12}', value) for value in (error.first, error.second)):
            message = (f'plan.md: characterization needs exclusive present test paths: '
                       f'task {error.first} overlaps task {error.second}; consult the plan for claims and owners')
        else:
            message = 'plan.md: characterization needs exclusive present test paths'
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except KnownContract as error:
        if error.reason in PORTABLE_CHECKS:
            print(serialize_diagnostic({'status': 'error', 'message': 'verify: portable evidence check failed',
                                        'code': error.reason}))
            return 1
        messages = {
            'marker_required': 'plan.md: visible bridge task contract marker required',
            'skill_receipts': 'verify: independent skill receipts required from the coordinator',
            'portable_receipts': 'verify: independent portable receipts and retrospective required from the coordinator',
            'reference_repo_required': 'Rule reference requires planning --repo <repository root>',
            'reference_repo_invalid': 'Rule reference requires the containing Git repository root',
            'reference_inside_change': 'Rule reference must point outside the consuming change',
            'reference_unreadable': 'Rule reference: cannot safely read source',
            'reference_limit': 'Rule reference input limit exceeded',
            'characterization_manifest': 'plan.md: map each manifest path to a task when using characterization',
            'characterization_present': 'plan.md: characterization test path needs a present manifest entry',
            'rule_needs_task_contract': 'plan.md: Bridge task contract: 1 required with rule contract',
            'rule_requires_red_green': 'plan.md: rule-linked tasks require RED/GREEN evidence',
            'specs_missing': 'specs/: missing spec.md',
            'verify_visible_sections': 'verify.md: required sections must use visible Markdown, not indented code',
            'specs_linked': 'specs/: linked specs, directories or unclassifiable targets are not supported',
            'specs_search_limit': 'specs/: directory search limit exceeded',
            'specs_input_limit': 'specs/: spec input limit exceeded',
        }
        code = 'missing_input' if error.reason == 'specs_missing' else 'invalid_input'
        print(serialize_diagnostic({'status': 'error', 'message': messages.get(error.reason, 'invalid contract'),
                          'code': code}))
        return 1
    except InvalidDuplicateRule as error:
        message = 'duplicate Rule'
        if re.fullmatch(r'BR-[A-Za-z0-9][A-Za-z0-9_-]{0,95}', error.rule):
            message += ' ' + error.rule
        if 1 <= error.line <= 4 * 1024 * 1024:
            message = f'specs:{error.line}: {message}'
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except InvalidDecision as error:
        message = 'invalid Decision'
        if 1 <= error.line <= 4 * 1024 * 1024:
            message = f'specs:{error.line}: expected one Decision: approved|proposed|blocked'
        print(serialize_diagnostic({'status': 'error', 'message': message, 'code': 'invalid_input'}))
        return 1
    except InvalidScenario as error:
        reasons = {'scenario_id_missing': 'expected exactly one Scenario ID',
                   'scenario_id_invalid_or_duplicate': 'expected exactly one unique Scenario ID'}
        if error.reason not in reasons or not 1 <= error.line <= 4 * 1024 * 1024:
            print(serialize_diagnostic({'status': 'error', 'message': 'invalid contract', 'code': 'invalid_input'}))
        else:
            print(serialize_diagnostic({'status': 'error', 'message': f'specs:{error.line}: scenario: {reasons[error.reason]}',
                              'code': 'invalid_input', 'reason': error.reason}))
        return 1
    except RuleBlocked as error:
        ids = [task for task in error.task_ids
               if len(task) <= 256 and re.fullmatch(r'[0-9]+\.[0-9]+', task)][:16]
        print(serialize_diagnostic({'status': 'error', 'message': 'verify: rule-blocked tasks: ' + ', '.join(ids),
                          'code': 'rule_blocked', 'rule_blocked_tasks': ids,
                          'rule_blocked_observed': len(error.task_ids),
                          'rule_blocked_truncated': len(ids) != len(error.task_ids)}))
        return 1
    except StaleCandidate:
        print(serialize_diagnostic({'status': 'error', 'message': 'reviewed candidate is stale', 'code': 'stale_candidate'}))
        return 1
    except StaleProjection:
        print(serialize_diagnostic({'status': 'error', 'message': 'projection snapshot is stale', 'code': 'stale_projection_snapshot'}))
        return 1
    except IndeterminateHolds:
        print(serialize_diagnostic({'status': 'error', 'message': 'decision holds are indeterminate', 'code': 'holds_indeterminate'}))
        return 1
    except InvalidContract:
        print(serialize_diagnostic({'status': 'error', 'message': 'invalid contract', 'code': 'invalid_input'}))
        return 1
    except FileNotFoundError:
        print(serialize_diagnostic({'status': 'error', 'message': 'required input is missing', 'code': 'missing_input'}))
        return 1
    except (Invalid, OSError, UnicodeError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired):
        print(serialize_diagnostic({'status': 'error', 'message': 'invalid or incomplete input', 'code': 'invalid_input'}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
