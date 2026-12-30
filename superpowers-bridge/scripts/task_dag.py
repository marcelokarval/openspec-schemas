#!/usr/bin/env python3
"""Project declared dependencies and checkboxes without changing a change directory."""

from __future__ import annotations

import argparse
from collections import defaultdict, deque
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass, field
import errno
import os
from pathlib import Path
import re
import stat
import sys
from typing import Literal, NoReturn, TypeAlias, TypeGuard
import unicodedata


ID = r"[0-9]+\.[0-9]+"
PLAN_TASK = re.compile(rf"##[ \t]+Task[ \t]+({ID})(?:[ \t]*:[ \t]*(.*))?[ \t]*$")
CHECKBOX = re.compile(rf"-[ \t]+\[([ xX~])\][ \t]+({ID})(?:[ \t]+(.*))?[ \t]*$")
# Up to three leading spaces are still a list item in legacy Markdown.
LEGACY_INDENTED_BOX = re.compile(rf" {{1,3}}-[ \t]+\[([ xX~])\][ \t]+({ID})[ \t]+(\S.*)$")
# A link label must not be one of the reserved checkbox marks.
TASK_DOC_LINK = re.compile(
    r'\[(?![ xX~]?\])[^\]\r\n]+\]'
    r'(?:\[[^\[\]\r\n]*\]|\((?:<[^<>\r\n]+>|[^ \t<>]+)'
    r"""(?:[ \t]+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\((?:\\.|[^)\\])*\)))?\))"""
)
LIST_ITEM = r"[-+*]|[0-9]+[.)]"
CHECKBOX_CANDIDATE = re.compile(rf"^\s*(?:(?:{LIST_ITEM})\s+|>\s*)*(?:{LIST_ITEM})\s*\[")
PENDING_STATE = re.compile(r"([ \t~]+)\](?=[ \t]|$)")
SECTION = re.compile(r"^ {0,3}#{1,2}(?:[ \t]|$)")
SETEXT_UNDERLINE = re.compile(r" {0,3}(?:-+|=+)[ \t]*")
NON_PARAGRAPH = re.compile(r"^ {0,3}(?:#{1,6}(?:[ \t]|$)|>|(?:[-+*]|[0-9]{1,9}[.)])[ \t])")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
RAW_HTML = re.compile(r"^[ \t]*<(?:[!?]|/?[A-Za-z][A-Za-z0-9-]*(?=[ \t/>]|$))")
INLINE_COMMENT_TOKEN = re.compile(r"`+|<!--|-->")
DEPENDS_ON = "- Depends on:"
MAX_ARTIFACT_BYTES = 4 * 1024 * 1024
NOTE = ("[x] is not acceptance; [~] does not prove execution or satisfy dependencies. "
        "Readiness does not imply authorization or safe parallelism.")
CONTRACT_MARKER = "Bridge task contract: 1"
PORTABLE_MARKER = "Bridge task contract: 2"
RULE_CONTRACT_MARKER = "Bridge rule contract: 1"
MARKER_PREFIX = re.compile(r"^ {0,3}Bridge[ \t]+task[ \t]+contract[ \t]*:", re.I | re.ASCII)
RULE_CONTRACT_PREFIX = re.compile(r"^ {0,3}Bridge[ \t]+rule[ \t]+contract[ \t]*:", re.I | re.ASCII)
PROSE_FIELDS = ("Outcome", "Owner/resolver", "Inputs", "Acceptance", "Stop", "Resume")
LIST_FIELDS = ("Write paths", "Exclusions", "Shared resources")
CONTRACT_FIELDS = frozenset((*PROSE_FIELDS, *LIST_FIELDS, "Needs", "Produces", "Depends on", "Test evidence"))
PORTABLE_FIELDS = frozenset(("Trace", "Profiles", "Check", "Semantic review"))
TRACE_ID = r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}"
TRACE = re.compile(rf"((?:REQ|DELTA)-{TRACE_ID}) => (DEC-{TRACE_ID})")
FIELD_PREFIX = re.compile(rf"^([ \t]*)({LIST_ITEM})[ \t]+")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]*")
PATH_PART = re.compile(r"[A-Za-z0-9_.@+-]+")
PLACEHOLDER = re.compile(r"\b(?:TBD|TODO|TBA|FIXME)\b|<[^<>]*>|\{\{[^{}]*\}\}", re.I)
MAX_CLAIM_LENGTH = 1024


class ContractError(ValueError):
    """A structural error safe to report without echoing raw content."""


class MarkupError(ContractError):
    """A Markdown structural error with controlled kind and source position."""

    def __init__(self, artifact: str, line: int, kind: str) -> None:
        self.artifact, self.line, self.kind = artifact, line, kind
        reasons = {
            'escaped comment delimiter': 'escaped comment delimiter; use a fenced example',
            'comment delimiter in inline code or after an unmatched backtick run': 'comment delimiter in inline code or after an unmatched backtick run; use a fenced example',
            'comment must close on the same line': 'comment must close on the same line; use a fenced example',
            'inline code must close on the same line': 'inline code must close on the same line; use a fenced example',
            'raw_html': 'raw HTML blocks are not supported; use a fenced example',
            'indented_fence': 'indented fence opener; start examples in column 0',
            'fence_unclosed': 'unclosed fence or comment',
            'block_comment_close': 'close block comments on a separate line',
            'block_comment_unclosed': 'unclosed block comment',
        }
        safe_artifact = artifact if artifact in ('plan.md', 'tasks.md', 'verify.md') else 'specs'
        safe_line = line if 1 <= line <= 4 * 1024 * 1024 else 0
        super().__init__(f'{safe_artifact}:{safe_line}: {reasons.get(kind, "invalid markup")}')


class TaskDiagnostic(ContractError):
    """Controlled task-contract failure, without carrying task prose."""

    def __init__(self, kind: str, task: str = '', field_name: str = '', line: int = 0,
                 related: str = '') -> None:
        self.kind, self.task, self.field_name, self.line, self.related = kind, task, field_name, line, related
        super().__init__(format_task_diagnostic(kind, task, field_name, line, related))


class GraphDiagnostic(ContractError):
    """Known graph failure with bounded, syntactically validated task IDs."""

    def __init__(self, kind: str, ids: Sequence[str], artifact: str = '', line: int = 0,
                 related: Sequence[str] = ()) -> None:
        self.kind, self.ids, self.artifact, self.line, self.related = kind, tuple(ids), artifact, line, tuple(related)
        super().__init__(format_graph_diagnostic(kind, ids, artifact, line, related))


def format_graph_diagnostic(kind: str, ids: Sequence[str], artifact: str = '', line: int = 0,
                            related: Sequence[str] = ()) -> str:
    """Render known graph errors without forwarding arbitrary exception text."""
    reasons = {'id_mismatch': 'ID mismatch', 'duplicate': 'duplicate task ID',
               'unknown': 'unknown dependency', 'self': 'self-dependency',
               'cycle': 'dependency cycle', 'empty': 'no task IDs',
               'duplicate_dependency': 'duplicate dependency',
               'duplicate_depends_on': 'duplicate Depends on declaration',
               'invalid_depends_on': 'invalid Depends on value; expected none or task IDs'}
    message = reasons.get(kind, 'invalid task contract')
    safe = [value for value in ids if len(value) <= 256 and re.fullmatch(r'[0-9]+\.[0-9]+', value)][:16]
    if kind == 'id_mismatch':
        safe_related = [value for value in related
                        if len(value) <= 256 and re.fullmatch(r'[0-9]+\.[0-9]+', value)][:16]
        left = ', '.join(safe) or 'none'
        right = ', '.join(safe_related) or 'none'
        if len(safe) != len(ids):
            left += ' (additional IDs omitted)'
        if len(safe_related) != len(related):
            right += ' (additional IDs omitted)'
        return f'ID mismatch: only in plan.md: {left}; only in tasks.md: {right}'
    if safe:
        if kind == 'unknown' and len(safe) == 2:
            message = f'task {safe[0]}: unknown dependency {safe[1]}'
        elif kind == 'invalid_depends_on' and len(safe) == 1:
            message = f'task {safe[0]}: invalid Depends on value; expected none or task IDs'
        else:
            message += ' ' + ', '.join(safe)
    if len(safe) != len(ids):
        message += ' (additional IDs omitted)'
    if artifact in ('plan.md', 'tasks.md') and 1 <= line <= MAX_ARTIFACT_BYTES:
        message = f'{artifact}:{line}: {message}'
    elif artifact in ('plan.md', 'tasks.md'):
        message = f'{artifact}: {message}'
    return message


def format_task_diagnostic(kind: str, task: str, field_name: str, line: int, related: str = '') -> str:
    """Render only recognized reasons, field names and bounded locations."""
    reasons = {
        'marker': 'unknown, malformed or duplicate bridge task contract marker',
        'index_marker': 'expected matching visible bridge task contract markers in plan.md and tasks.md',
        'late_marker': 'the v2 bridge task contract marker must appear before the first task',
        'late_index_marker': 'the v2 bridge task contract marker must appear before the first checkbox',
        'rule_marker': 'when declared, put one visible Bridge rule contract: 1 before the first task',
        'skill_marker': 'Bridge skill contract: 1 required for task contract 2',
        'checkbox': 'expected a top-level checkbox with a task ID and description',
        'required_field': 'expected one nonempty field declaration',
        'invalid_claim': 'invalid field; expected unique exact entries or none',
        'missing_dependencies': 'missing Depends on declaration',
        'concrete_field': 'field needs a concrete value',
        'output_identifier': 'Produces needs an exact output identifier',
        'characterization': 'Test evidence requires one characterization declaration and explicit test write paths',
        'overlap_exclusions': 'Write paths overlap Exclusions',
        'needs_output': 'Needs requires one exact output per dependency (or none for a root)',
        'needs_dependencies': 'Needs must name exactly the IDs in Depends on (or none for a root)',
        'field_indent': "field requires an unindented '-' list item",
        'needs_mismatch': 'Needs output does not match dependency Produces',
        'invalid_trace': 'expected unique REQ-id or DELTA-id => DEC-id links in',
        'invalid_profiles': 'expected ordered executor, reviewer and QA keys in',
        'invalid_check': 'expected unique literal test targets in',
        'semantic_review': 'expected independent for',
    }
    message = reasons.get(kind, 'invalid task contract')
    if field_name in CONTRACT_FIELDS or field_name in PORTABLE_FIELDS:
        message += f' {field_name}'
    if kind == 'needs_mismatch' and re.fullmatch(r'[0-9]{1,12}\.[0-9]{1,12}', related):
        message += f' task {related}'
    if re.fullmatch(r'[0-9]{1,12}\.[0-9]{1,12}', task):
        message = f'task {task}: {message}'
    if kind == 'checkbox' and 1 <= line <= MAX_ARTIFACT_BYTES:
        return f'tasks.md:{line}: {message}'
    if kind in ('index_marker', 'late_index_marker'):
        return f'tasks.md: {message}'
    if kind == 'field_indent' and 1 <= line <= MAX_ARTIFACT_BYTES:
        return f'plan.md:{line}: {message}'
    return f'plan.md: {message}'


@dataclass
class PlannedTask:
    """One task and its declared dependencies, outputs and resource claims."""

    title: str
    parents: tuple[str, ...] | None = None
    fields: dict[str, list[str]] = field(default_factory=dict)
    output: str = ""
    needs: dict[str, str] = field(default_factory=dict)
    writes: tuple[str, ...] = ()
    resources: tuple[str, ...] = ()
    characterization: bool = False
    skills: dict[str, tuple[str, ...]] = field(default_factory=dict)


Checkboxes: TypeAlias = dict[str, tuple[str, str]]
TaskPlan: TypeAlias = dict[str, PlannedTask]
TaskState: TypeAlias = Literal["unknown", "marked", "checked", "ready", "inconsistent", "blocked"]
Children: TypeAlias = dict[str, list[str]]
States: TypeAlias = dict[str, TaskState]
Graph: TypeAlias = tuple[list[str], Children, States]


def id_key(task_id: str) -> tuple[tuple[tuple[int, str], ...], str]:
    """Sort task IDs by numeric components, with the complete ID as a tiebreaker."""
    # Sort numerically without converting untrusted decimal strings to integers.
    parts = [part.lstrip("0") for part in task_id.split(".")]
    return tuple((len(part), part) for part in parts), task_id


def is_escaped(line: str, start: int) -> bool:
    """Return whether an odd number of backslashes precedes this token."""
    backslash_start = start
    while backslash_start > 0 and line[backslash_start - 1] == "\\":
        backslash_start -= 1
    return (start - backslash_start) % 2 == 1


def strip_comments(line: str, *, strict: bool, allow_block: bool) -> tuple[str, bool, str | None]:
    """Return visible text, whether a block opened, and any delimiter ambiguity."""
    # Strict artifacts never carry inline syntax into a subsequent line.
    # Marker discovery still skips legacy comment blocks used as examples.
    parts: list[str] = []
    scan = keep_from = code_width = 0
    ambiguity = None
    while (match := INLINE_COMMENT_TOKEN.search(line, scan)) is not None:
        token = match[0]
        scan = match.end()
        start = match.start()
        if token.startswith("`"):
            width = len(token)
            if not code_width:
                # A backslash can escape the first backtick outside code only.
                code_width = width - is_escaped(line, start)
            elif code_width == width:
                code_width = 0
            continue
        if is_escaped(line, start):
            ambiguity = ambiguity or "escaped comment delimiter"
            continue
        if code_width:
            ambiguity = ambiguity or "comment delimiter in inline code or after an unmatched backtick run"
            continue
        if token == "<!--":
            end = line.find("-->", scan)
            if end == -1 and (strict or not allow_block or not re.match(r"^ {0,3}\S", line)):
                ambiguity = ambiguity or "comment must close on the same line"
                # Keep this opener literal even during marker discovery.
                break
            # A space prevents joining fragments into a structural token.
            parts.extend((line[keep_from:start], " "))
            if end == -1:
                return "".join(parts), True, ambiguity
            scan = keep_from = end + 3
    if strict and code_width:
        ambiguity = ambiguity or "inline code must close on the same line"
    return "".join((*parts, line[keep_from:])), False, ambiguity


def valid_fence_opener(marker: re.Match[str] | None) -> TypeGuard[re.Match[str]]:
    """Accept a matched fence unless its backtick info string contains backticks."""
    return marker is not None and (marker[1][0] == "~" or "`" not in marker[2])


def content_lines(text: str, *, contract: bool = False, strict: bool = False,
                  artifact: str = "plan.md") -> Iterator[tuple[int, str]]:
    """Recognize only our Markdown subset, skipping fenced examples and block comments."""
    fence = None
    comment = False

    def check_markup(line: str, number: int, *, allow_block: bool = True) -> tuple[str, bool]:
        comment_open = False
        if "<!--" in line or "-->" in line or (strict and "`" in line):
            line, comment_open, ambiguity = strip_comments(line, strict=strict, allow_block=allow_block)
            if strict and ambiguity:
                raise MarkupError(artifact, number, ambiguity)
        if strict and RAW_HTML.match(line):
            raise MarkupError(artifact, number, 'raw_html')
        return line, comment_open

    # Text files are read with universal newlines. Unicode separators in titles
    # must not turn into structural line breaks.
    for number, line in enumerate(text.split("\n"), 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                if not marker[2].strip(" \t"):
                    fence = None
            continue
        if comment:
            _, close, suffix = line.partition("-->")
            if close:
                # A permissive reader must keep a second opener on the same
                # line. The closing line itself never supplies visible metadata.
                if not strict:
                    suffix = suffix.lstrip(" \t")
                _, comment = check_markup(suffix, number, allow_block=not strict)
            continue
        if not contract and line.lstrip(" \t").startswith("<!--"):
            _, comment = check_markup(line.lstrip(" \t"), number)
            continue
        if strict and line.startswith((" ", "\t")) and valid_fence_opener(FENCE.match(line.lstrip(" \t"))):
            raise MarkupError(artifact, number, 'indented_fence')
        if valid_fence_opener(marker):
            fence = marker[1]
            continue
        if contract or "<!--" in line:
            # Keep source line numbers; an inline comment cannot supply a field value.
            line, comment = check_markup(line, number)
        yield number, line
    if strict and (fence or comment):
        raise MarkupError(artifact, 0, 'fence_unclosed')


def task_markers(text: str, *, index: bool = False) -> tuple[list[str], bool]:
    """Find visible task markers and whether v2 occurs after a task entry."""
    markers: list[str] = []
    seen_entry, late = False, False
    for _, line in content_lines(text, contract=True):
        if MARKER_PREFIX.match(line):
            markers.append(line)
            late |= seen_entry and line == PORTABLE_MARKER
        elif index:
            if (prefix := CHECKBOX_CANDIDATE.match(line)) and not TASK_DOC_LINK.match(line, prefix.end() - 1):
                seen_entry = True
        elif PLAN_TASK.fullmatch(line):
            seen_entry = True
    return markers, late


def task_contract_version(text: str) -> Literal[1, 2] | None:
    """Select an exact visible contract; keep the historical v1 whitespace rules."""
    markers, late = task_markers(text)
    if not markers:
        return None
    if markers == [PORTABLE_MARKER]:
        if late:
            raise TaskDiagnostic('late_marker')
        return 2
    if len(markers) == 1 and markers[0].strip(" \t") == CONTRACT_MARKER:
        return 1
    raise TaskDiagnostic('marker')


def validate_index_marker(text: str, *, portable: bool) -> None:
    """Match a v2 plan to its index without changing historical index prose."""
    markers, late = task_markers(text, index=True)
    if portable:
        invalid = markers != [PORTABLE_MARKER]
        if late and not invalid:
            raise TaskDiagnostic('late_index_marker')
    else:
        invalid = any(line.strip(" \t") == PORTABLE_MARKER for line in markers)
    if invalid:
        raise TaskDiagnostic('index_marker')


def marked_contract(text: str) -> bool:
    """Recognize a supported task marker without importing other bundle scripts."""
    version = task_contract_version(text)
    if version is None and any(SKILL_PREFIX.match(line) for _, line in content_lines(text, contract=True)):
        raise ContractError('skill declarations require a task contract')
    return version is not None


def contract_lines(text: str, artifact: str = "plan.md") -> Iterator[tuple[int, str]]:
    """Yield numbered visible lines in the strict contract Markdown subset."""
    return content_lines(text, contract=True, strict=True, artifact=artifact)


def pending_checkbox(line: str) -> bool:
    """Recognize an unchecked or provisional item in a visible Markdown line."""
    prefix = CHECKBOX_CANDIDATE.match(line)
    state = PENDING_STATE.match(line, prefix.end()) if prefix else None
    if not state:
        return False
    mark = state[1].strip(" \t")
    return mark == "~" or (not mark and " " in state[1])


def marked_field(line: str, number: int, task_id: str, *, portable: bool = False) -> tuple[str, str] | None:
    """Read a recognized microcontract field, rejecting incorrect bullet placement."""
    prefix = FIELD_PREFIX.match(line)
    if not prefix:
        return None
    name, colon, value = line[prefix.end():].partition(":")
    name = " ".join(name.split())
    if not colon or not (name in CONTRACT_FIELDS or portable and name in PORTABLE_FIELDS):
        return None
    if prefix[1] or prefix[2] != "-":
        raise TaskDiagnostic('field_indent', task_id, name, number)
    return name, value.strip(" \t")


SKILL_PREFIX = re.compile(r'^\s*(?:Bridge\s+skill\s+contract\b|[-*+]\s+Skills\s+\w+\s*:)', re.I)
SKILL_FIELD = re.compile(r'- Skills (executor|reviewer|qa): (.+)')


def read_plan(text: str, *, marked: bool = False, require_skills: bool = False,
              portable: bool = False) -> TaskPlan:
    """Parse tasks by ID, using strict microcontracts only for marked plans."""
    tasks: TaskPlan = {}
    current = None
    previous_number, previous_paragraph = 0, False
    source = contract_lines(text) if marked else content_lines(text)
    skill_marker = False
    rule_marker = False
    for number, line in source:
        underline = SETEXT_UNDERLINE.fullmatch(line)
        setext_heading = underline and previous_paragraph and number == previous_number + 1
        previous_number = number
        previous_paragraph = (bool(line.strip(" \t")) and not underline
                              and not line.startswith(("    ", "\t"))
                              and not NON_PARAGRAPH.match(line))
        if portable and RULE_CONTRACT_PREFIX.match(line):
            if line != RULE_CONTRACT_MARKER or tasks or rule_marker:
                raise TaskDiagnostic('rule_marker')
            rule_marker = True
            continue
        if marked and SKILL_PREFIX.match(line):
            if line == 'Bridge skill contract: 1' and not tasks and not skill_marker:
                skill_marker = True
                continue
            if portable and not skill_marker:
                raise TaskDiagnostic('skill_marker')
            entry = SKILL_FIELD.fullmatch(line)
            if not entry or not skill_marker or current is None or entry[1] in tasks[current].skills:
                raise ContractError(f'plan.md:{number}: misplaced, invalid or duplicate skill declaration')
            tasks[current].skills[entry[1]] = () if entry[2] == 'none' else tuple(entry[2].split(', '))
            continue
        match = PLAN_TASK.fullmatch(line)
        if match:
            current, title = match.groups()
            if current in tasks:
                raise GraphDiagnostic('duplicate', [current], 'plan.md', number)
            tasks[current] = PlannedTask(title or "")
        elif SECTION.match(line) or setext_heading:
            current = None
        elif current is not None:
            if marked:
                field_decl = marked_field(line, number, current, portable=portable)
            else:
                field_decl = (("Depends on", line[len(DEPENDS_ON):].strip(" \t"))
                              if line.startswith(DEPENDS_ON) else None)
            if field_decl is None:
                continue
            name, value = field_decl
            task = tasks[current]
            if name != "Depends on":
                task.fields.setdefault(name, []).append(value)
                continue
            if task.parents is not None:
                raise GraphDiagnostic('duplicate_depends_on', [current], 'plan.md', number)
            parents = () if value == "none" else tuple(
                parent.strip(" \t") for parent in value.split(",")
            )
            if not all(re.fullmatch(ID, parent) for parent in parents):
                raise GraphDiagnostic('invalid_depends_on', [current], 'plan.md', number)
            if len(set(parents)) != len(parents):
                raise GraphDiagnostic('duplicate_dependency', [current], 'plan.md', number)
            task.parents = tuple(sorted(parents, key=id_key))
    if (require_skills or portable) and not skill_marker:
        if portable:
            raise TaskDiagnostic('skill_marker')
        raise ContractError('Bridge skill contract: 1 required')
    if skill_marker:
        from skill_contract import validate
        try:
            validate({key: task.skills for key, task in tasks.items()})
        except ValueError as error:
            raise ContractError(str(error)) from error
    return tasks


def read_checkboxes(text: str, *, marked: bool = False) -> Checkboxes:
    """Read each task ID, mark, and title; reject duplicates and malformed marked items."""
    tasks: Checkboxes = {}
    source = contract_lines(text, "tasks.md") if marked else content_lines(text)
    for number, line in source:
        match = CHECKBOX.fullmatch(line)
        if marked:
            prefix = CHECKBOX_CANDIDATE.match(line)
            if (prefix and not TASK_DOC_LINK.match(line, prefix.end() - 1)
                    and (not match or not match[3] or not prose(match[3]))):
                raise TaskDiagnostic('checkbox', line=number)
        elif not match:
            match = LEGACY_INDENTED_BOX.fullmatch(line)
        if match:
            mark, task_id, title = match.groups()
            if task_id in tasks:
                raise GraphDiagnostic('duplicate', [task_id], 'tasks.md', number)
            tasks[task_id] = (mark.lower(), title or "")
    return tasks


def prose(value: str) -> bool:
    """Check that contract prose contains text rather than a placeholder."""
    return (any(char.isalnum() for char in value) and not PLACEHOLDER.search(value)
            and value.strip(" `*_[]().").lower() not in {"none", "n/a", "na", "pending", "placeholder"})


def token(value: str) -> bool | None:
    """Check a bounded identifier, returning None when its syntax does not match."""
    return len(value) <= MAX_CLAIM_LENGTH and TOKEN.fullmatch(value) and prose(value)


def exact_path(value: str) -> bool:
    """Recognize a bounded relative path with literal, non-traversing segments."""
    return (len(value) <= MAX_CLAIM_LENGTH and value.lower() != "none" and not PLACEHOLDER.search(value)
            and all(part not in {".", ".."} and PATH_PART.fullmatch(part) for part in value.split("/")))


def path_prefixes(path: str) -> Iterator[str]:
    """Yield proper slash-separated ancestors of a literal relative path."""
    return (path[:match.start()] for match in re.finditer("/", path))


def validate_task(task_id: str, task: PlannedTask, *, portable: bool = False) -> None:
    """Validate one marked microcontract and populate its claims and exact dependencies."""
    def invalid(kind: str, field_name: str = '') -> NoReturn:
        raise TaskDiagnostic(kind, task_id, field_name)

    def required(name: str) -> str:
        values = task.fields.get(name, [])
        if len(values) != 1 or not values[0]:
            invalid('required_field', name)
        return values[0]

    def claims(name: str, valid: Callable[[str], bool | None]) -> tuple[str, ...]:
        value = required(name)
        items = () if value == "none" else tuple(item.strip(" \t") for item in value.split(","))
        if len(items) != len(set(items)) or not all(valid(item) for item in items):
            invalid('invalid_claim', name)
        return items

    if task.parents is None:
        invalid('missing_dependencies')
    for name in PROSE_FIELDS:
        value = required(name)
        if not (name == "Inputs" and value == "none") and not prose(value):
            invalid('concrete_field', name)
    if portable:
        targets: set[str] = set()
        traces = task.fields.get("Trace", ())
        if not traces:
            invalid('required_field', 'Trace')
        for value in traces:
            match = TRACE.fullmatch(value)
            if not match or match[1] in targets:
                invalid('invalid_trace', 'Trace')
            targets.add(match[1])
        profiles = required("Profiles").split(", ")
        if len(profiles) != 3 or not all(token(key) for key in profiles):
            invalid('invalid_profiles', 'Profiles')
        checks = required("Check").split(", ")
        if len(set(checks)) != len(checks) or not all(exact_path(path) and prose(path) for path in checks):
            invalid('invalid_check', 'Check')
        if required("Semantic review") != "independent":
            invalid('semantic_review', 'Semantic review')
    task.output = required("Produces")
    if not token(task.output):
        invalid('output_identifier')
    task.writes = claims("Write paths", exact_path)
    if "Test evidence" in task.fields:
        if task.fields["Test evidence"] != ["characterization"] or not task.writes:
            invalid('characterization')
        task.characterization = True
    exclusions = set(claims("Exclusions", exact_path))
    writes = set(task.writes)
    if (exclusions & writes or any(exclusions.intersection(path_prefixes(p)) for p in writes)
            or any(writes.intersection(path_prefixes(p)) for p in exclusions)):
        invalid('overlap_exclusions')
    task.resources = claims("Shared resources", token)

    values = task.fields.get("Needs", [])
    if not task.parents and values == ["none"]:
        return
    for value in values:
        match = re.fullmatch(rf"({ID})[ \t]+=>[ \t]+({TOKEN.pattern})", value)
        if not match or not token(match[2]) or match[1] in task.needs:
            invalid('needs_output')
        task.needs[match[1]] = match[2]
    if not task.parents or task.needs.keys() != set(task.parents):
        invalid('needs_dependencies')


def read_contract(plan_text: str, tasks_text: str, *, require_skills: bool = False) -> tuple[TaskPlan, Checkboxes, Graph]:
    """Validate marked content and return the same graph model used by the DAG CLI."""
    try:
        version = task_contract_version(plan_text)
        portable = version == 2
        validate_index_marker(tasks_text, portable=portable)
        plan = read_plan(plan_text, marked=True, require_skills=require_skills, portable=portable)
        boxes = read_checkboxes(tasks_text, marked=True)
        graph = derive_graph(plan, boxes)
        for task_id in graph[0]:
            validate_task(task_id, plan[task_id], portable=portable)
        for task_id in graph[0]:
            for parent, output in plan[task_id].needs.items():
                if output != plan[parent].output:
                    raise TaskDiagnostic('needs_mismatch', task=task_id, related=parent)
    except ContractError:
        raise
    except ValueError as error:
        raise ContractError(str(error)) from error
    return plan, boxes, graph


def derive_graph(plan: TaskPlan, checkboxes: Checkboxes) -> Graph:
    """Build a validated task graph and derive dependency-aware readiness states."""
    if plan.keys() != checkboxes.keys():
        plan_only = sorted(plan.keys() - checkboxes.keys(), key=id_key)
        tasks_only = sorted(checkboxes.keys() - plan.keys(), key=id_key)
        raise GraphDiagnostic('id_mismatch', plan_only, related=tasks_only)

    if not plan:
        raise GraphDiagnostic('empty', [])

    ids = sorted(plan, key=id_key)
    children: Children = {task_id: [] for task_id in ids}
    indegree: dict[str, int] = {}
    for task_id in ids:
        parents = plan[task_id].parents or ()
        indegree[task_id] = len(parents)
        for parent in parents:
            if parent == task_id:
                raise GraphDiagnostic('self', [task_id])
            if parent not in plan:
                raise GraphDiagnostic('unknown', [task_id, parent], 'plan.md')
            children[parent].append(task_id)

    # Topological evaluation: only a consistent checked predecessor can
    # satisfy an edge. A checkbox alone cannot hide an unmet ancestor.
    queue = deque(task_id for task_id in ids if not indegree[task_id])
    states: States = {}
    while queue:
        task_id = queue.popleft()
        parents = plan[task_id].parents
        mark, _ = checkboxes[task_id]
        state: TaskState
        if parents is None:
            state = "unknown"
        elif mark == "~":
            state = "marked"
        elif all(states[parent] == "checked" for parent in parents):
            state = "checked" if mark == "x" else "ready"
        else:
            state = "inconsistent" if mark == "x" else "blocked"
        states[task_id] = state
        for child in children[task_id]:
            indegree[child] -= 1
            if not indegree[child]:
                queue.append(child)
    if len(states) != len(ids):
        raise GraphDiagnostic('cycle', [task_id for task_id in ids if indegree[task_id]])
    return ids, children, states


def clean_title(text: str) -> str:
    """Normalize a user title for text and Mermaid without carrying markup through."""
    # No entities, directives, HTML, escapes or Markdown syntax from input.
    text = re.sub(r"<!--.*?-->", "", text)
    safe = "".join(
        char if unicodedata.category(char)[0] in "LMN" or char in " .,:()/+-" else " "
        for char in text
    )
    return " ".join(safe.split()).strip(" .")


def render_ascii(ids: list[str], plan: TaskPlan, checkboxes: Checkboxes, children: Children,
                 states: States, titles: dict[str, str], claims: list[str] | None = None) -> str:
    """Render declared edges, task states and optional claim projections as text."""
    def endpoints(members: Sequence[str]) -> str:
        return members[0] if len(members) == 1 else "{" + ", ".join(members) + "}"

    lines = ["Task DAG (declared edges; prerequisite --> dependent)"]
    for task_id in ids:
        parents = plan[task_id].parents
        if children[task_id]:
            lines.append(f"  {task_id} --> {endpoints(children[task_id])}")
        elif not parents:
            lines.append(f"  {task_id} ({'unknown' if parents is None else 'no edges'})")
        if parents and len(parents) > 1:
            lines.append(f"  {endpoints(parents)} --> {task_id} (join)")

    rows = [("ID", "Box", "Status", "Depends on", "Title")]
    for task_id in ids:
        parents = plan[task_id].parents
        depends = "unknown" if parents is None else ", ".join(parents) or "none"
        rows.append((task_id, f"[{checkboxes[task_id][0]}]",
                     states[task_id], depends, titles[task_id]))
    # Cap alignment padding without truncating any cell.
    widths = [min(24, max(map(len, column))) for column in zip(*(row[:-1] for row in rows))]
    lines.append("")
    for row in rows:
        lines.append("  ".join(value.ljust(width) for value, width in zip(row[:-1], widths))
                     + "  " + row[-1])
    if claims is None:
        ready = ", ".join(task_id for task_id in ids if states[task_id] == "ready")
        claims = [f"Next front: {ready or 'none'}"]
    lines.extend(("", *claims, NOTE))
    return "\n".join(lines)


def render_mermaid(ids: list[str], checkboxes: Checkboxes, children: Children,
                   states: States, titles: dict[str, str]) -> str:
    """Render validated task IDs, sanitized titles, states and edges as Mermaid."""
    node = {task_id: "task_" + task_id.replace(".", "_") for task_id in ids}
    lines = ["flowchart LR", f"    %% {NOTE}"]
    for task_id in ids:
        mark = " [~]" if checkboxes[task_id][0] == "~" else ""
        label = f"{task_id} {titles[task_id]}{mark} ({states[task_id]})"
        lines.append(f'    {node[task_id]}["{label}"]')
    lines.extend(f"    {node[i]} --> {node[child]}" for i in ids for child in children[i])
    return "\n".join(lines)


@dataclass(frozen=True)
class FrontProjection:
    dependency_ready: tuple[str, ...]
    held: tuple[str, ...]
    reserved: tuple[str, ...]
    conflicts: tuple[str, ...]
    front: tuple[str, ...]


def project_front(plan: TaskPlan, graph: Graph, *, rule_blocked_tasks: Collection[str],
                  decision_holds: Collection[str]) -> FrontProjection:
    """Recompose from all ready tasks after excluding held transitive consumers."""
    ids, children, states = graph
    seeds = set(rule_blocked_tasks) | set(decision_holds)
    if not seeds <= set(ids):
        raise ValueError('unknown hold task')
    held = set(seeds)
    queue = deque(seeds)
    while queue:
        for child in children[queue.popleft()]:
            if child not in held:
                held.add(child)
                queue.append(child)
    paths: defaultdict[str, set[str]] = defaultdict(set)
    resources: defaultdict[str, set[str]] = defaultdict(set)
    ready = [task_id for task_id in ids if states[task_id] == "ready"]
    for task_id in ids:
        for path in plan[task_id].writes:
            paths[path].add(task_id)
        for resource in plan[task_id].resources:
            resources[resource].add(task_id)
    path_groups = {path: owners.copy() for path, owners in paths.items()}
    for path, owners in paths.items():
        for prefix in path_prefixes(path):
            if prefix in path_groups:
                path_groups[prefix].update(owners)

    locked_paths: set[str] = set()
    locked_prefixes: set[str] = set()
    locked_resources: set[str] = set()

    def reserve(task: PlannedTask) -> None:
        locked_paths.update(task.writes)
        for path in task.writes:
            locked_prefixes.update(prefix for prefix in path_prefixes(path) if prefix in paths)
        locked_resources.update(task.resources)

    for task_id in ids:
        if states[task_id] == "marked":
            reserve(plan[task_id])
    front: list[str] = []
    for task_id in ready:
        if task_id in held:
            continue
        task = plan[task_id]
        if locked_resources.intersection(task.resources) or any(
            path in locked_paths or path in locked_prefixes
            or locked_paths.intersection(path_prefixes(path)) for path in task.writes
        ):
            continue
        front.append(task_id)
        reserve(task)

    conflicts = tuple(f"  {kind} {claim}: {', '.join(sorted(owners, key=id_key))}"
                 for kind, groups in (("path", path_groups), ("resource", resources))
                 for claim, owners in sorted(groups.items()) if len(owners) > 1)
    return FrontProjection(tuple(ready), tuple(i for i in ids if i in held),
                           tuple(i for i in ids if states[i] == 'marked'), conflicts, tuple(front))


def projection_lines(projection: FrontProjection) -> list[str]:
    return [f"Dependency ready: {', '.join(projection.dependency_ready) or 'none'}",
            "Declared conflicts (not edges):", *(projection.conflicts or ("  none",)),
            f"Next front: {', '.join(projection.front) or 'none'}",
            "Projection covers declared conflicts only; [~] reserves claims without proving execution."]


def project_claims(ids: list[str], plan: TaskPlan, states: States) -> list[str]:
    """Keep the historical standalone view, without governance holds."""
    children: Children = {task_id: [] for task_id in ids}
    return projection_lines(project_front(plan, (ids, children, states), rule_blocked_tasks=(), decision_holds=()))


def decode_artifact(data: bytes, *, errors: str = "strict") -> str:
    """Decode UTF-8 with an optional BOM and normalize line endings to LF."""
    return data.decode("utf-8-sig", errors).replace("\r\n", "\n").replace("\r", "\n")


def read_artifact(change_fd: int, name: str) -> str:
    """Read one bounded, stable UTF-8 artifact without following symlinks."""
    try:
        mode = os.stat(name, dir_fd=change_fd, follow_symlinks=False).st_mode
        if stat.S_ISLNK(mode):
            raise ValueError(f"{name}: symbolic links are not allowed")
        if not stat.S_ISREG(mode):
            raise ValueError(f"{name}: expected a regular file")
        # Recheck the opened descriptor: the directory entry may have changed.
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=change_fd)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError(f"{name}: expected a regular file")
            if before.st_size > MAX_ARTIFACT_BYTES:
                raise ValueError(f"{name}: exceeds 4 MiB")
            with os.fdopen(fd, "rb", closefd=False) as source:
                data = source.read(before.st_size + 1)
            if len(data) > MAX_ARTIFACT_BYTES:
                raise ValueError(f"{name}: exceeds 4 MiB")
            after = os.fstat(fd)
            if (len(data) != before.st_size or before.st_size != after.st_size
                    or before.st_mtime_ns != after.st_mtime_ns
                    or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError(f"{name}: changed during read")
        finally:
            os.close(fd)
    except OSError as error:
        reason = ("symbolic links are not allowed" if error.errno == errno.ELOOP
                  else error.strerror)
        raise ValueError(f"cannot read {name}: {reason}") from error
    try:
        return decode_artifact(data)
    except UnicodeError as error:
        raise ValueError(f"cannot read {name}: not valid UTF-8") from error


class Arguments(argparse.Namespace):
    """Parsed DAG CLI input: the change directory and requested output format."""

    change: Path
    format: Literal["ascii", "mermaid"]


def main(argv: Sequence[str] | None = None) -> int:
    """Read a change and print its task graph, returning nonzero on invalid input."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--change", required=True, type=Path, help="directory with plan.md and tasks.md")
    parser.add_argument("--format", choices=("ascii", "mermaid"), default="ascii")
    args = Arguments()
    parser.parse_args(argv, namespace=args)

    try:
        plan: TaskPlan = {}
        if not all(hasattr(os, flag) for flag in ("O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK")):
            raise ValueError("safe artifact reads are not supported on this platform")
        try:
            change_fd = os.open(args.change, os.O_RDONLY | os.O_DIRECTORY)
        except OSError as error:
            raise ValueError(f"cannot open change directory: {error.strerror}") from error
        try:
            plan_text = read_artifact(change_fd, "plan.md")
            marked = marked_contract(plan_text)
            tasks_text = read_artifact(change_fd, "tasks.md")
            if not marked:
                validate_index_marker(tasks_text, portable=False)
                plan = read_plan(plan_text)
        finally:
            os.close(change_fd)
        if marked:
            plan, checkboxes, (ids, children, states) = read_contract(plan_text, tasks_text)
        else:
            checkboxes = read_checkboxes(tasks_text)
            ids, children, states = derive_graph(plan, checkboxes)
    except ValueError as error:
        print(f"task_dag: {error}", file=sys.stderr)
        return 2

    titles = {task_id: clean_title(plan[task_id].title) or clean_title(checkboxes[task_id][1])
              or "Task" for task_id in ids}
    claims = project_claims(ids, plan, states) if marked else None
    if args.format == "ascii":
        rendered = render_ascii(ids, plan, checkboxes, children, states, titles, claims)
    else:
        rendered = render_mermaid(ids, checkboxes, children, states, titles)
        if claims is not None:
            rendered += "\n" + "\n".join(f"    %% {line}" for line in claims)
    print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
