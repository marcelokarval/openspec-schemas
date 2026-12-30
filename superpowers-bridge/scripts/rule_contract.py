"""Structural business-rule contract. No semantic inference or external resolver."""
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
import re
from typing import TypeAlias, cast

from task_dag import (
    Checkboxes, ContractError, MarkupError, FENCE, NON_PARAGRAPH, PLAN_TASK, RULE_CONTRACT_MARKER,
    RULE_CONTRACT_PREFIX, SECTION, SETEXT_UNDERLINE, TRACE, TRACE_ID, content_lines, contract_lines,
    decode_artifact, exact_path, id_key, marked_field, task_contract_version, valid_fence_opener,
)

MARKER = RULE_CONTRACT_MARKER
DECISIONS = ('approved', 'proposed', 'blocked')
SUFFIX = r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}'
BR, AC = 'BR-' + SUFFIX, 'AC-' + SUFFIX
PAIR = re.compile(rf'({BR}) => ({AC})')
ANCHOR = r'[A-Za-z][A-Za-z0-9_-]{0,95}'
REFERENCE = re.compile(rf'({BR}) => ([^#\s]+)#({ANCHOR})')
FIELD = re.compile(r'^(Rule reference|Rule|Decision|Scenario ID|Rule scenario|Rule readiness):[ \t]*(.*)$')
TRACE_FIELD = re.compile(r'^(Requirement ID|Decision ID):[ \t]*(.*)$')
DELTA_FIELD = re.compile(r'^\*\*(Delta ID|Decision ID|Reason|Migration)\*\*:[ \t]*(.*)$')
RENAME_EDGE = re.compile(r'^-[ \t]+(FROM|TO):[ \t]+`### Requirement:[ \t]+([^`]+)`[ \t]*$')
RENAME_PREFIX = re.compile(r'^-[ \t]+(?:FROM|TO):')
TASK_FIELD_PREFIX = re.compile(r'^ {0,3}(?:[-+*][ \t]+)?Rule[ \t]+(?:scenario|readiness)[ \t]*:', re.I | re.ASCII)
HEADING = re.compile(r'^ {0,3}(#{1,6})(?:[ \t]+(.*)|$)')


class ScenarioIdError(ContractError):
    """Structured scenario-ID failure with a source line, never its title."""

    def __init__(self, reason: str, line: int) -> None:
        self.reason = reason
        self.line = line
        super().__init__('invalid scenario ID')


class DecisionError(ContractError):
    """Structured invalid-decision failure without source path or contents."""

    def __init__(self, line: int) -> None:
        self.line = line
        super().__init__('invalid decision')


class DuplicateRuleError(ContractError):
    """A duplicate declared rule with a bounded identifier and source line."""

    def __init__(self, rule: str, line: int) -> None:
        self.rule = rule
        self.line = line
        super().__init__('duplicate Rule')


class RuleDiagnostic(ContractError):
    """Known rule failure with typed fields and no source text."""

    def __init__(self, kind: str, first: str = '', second: str = '', task: str = '') -> None:
        self.kind, self.first, self.second, self.task = kind, first, second, task
        super().__init__('invalid rule contract')


def plan_marker(data: bytes) -> bool:
    """Detect the visible rule marker; reject invalid markers or orphan rule fields."""
    markers: list[str] = []
    fields = False
    for _, line in content_lines(decode_artifact(data, errors='replace'), contract=True):
        if RULE_CONTRACT_PREFIX.match(line):
            markers.append(line)
        fields |= bool(TASK_FIELD_PREFIX.match(line))
    if markers and markers != [MARKER]:
        raise RuleDiagnostic('rule_marker')
    if fields and not markers:
        raise RuleDiagnostic('rule_marker')
    return bool(markers)


def spec_lines(lines: list[str], path: str) -> Iterator[tuple[int, str]]:
    """Yield visible spec lines with source numbers, excluding block comments."""
    # Delta templates use standalone multiline HTML comments. Preserve line numbers
    # and let the shared strict parser police the remaining visible Markdown.
    lines = lines.copy()
    fence, comment = None, False
    for i, line in enumerate(lines):
        if comment:
            _, end, tail = line.partition('-->')
            if end and tail.strip():
                raise MarkupError(path, i + 1, 'block_comment_close')
            comment = not end
            lines[i] = ''
            continue
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif valid_fence_opener(marker):
            fence = marker[1]
        elif re.match(r'^ {0,3}<!--', line) and '-->' not in line:
            comment = True
            lines[i] = ''
    if comment:
        raise MarkupError(path, 0, 'block_comment_unclosed')
    return contract_lines('\n'.join(lines), path)


@dataclass
class Scenario:
    """A visible scenario heading and its optional stable identifier."""

    where: str
    title: str
    line: int
    id: str = ''

    def location(self) -> str:
        """Return the source location used in scenario diagnostics."""
        return f'{self.where}: scenario {self.title[:160]!r}'


@dataclass
class Requirement:
    """A visible requirement and its indexed material-rule declarations."""

    where: str
    anchor: str | None
    heading: str | None
    modified: bool
    line: int
    decisions: list[tuple[str, int, str, int]] = field(default_factory=list)
    scenario_headings: list[Scenario] = field(default_factory=list)
    rule: str = ''
    decision: str = ''
    reference: tuple[str, str] | None = None
    scenarios: set[str] = field(default_factory=set)
    requirement_id: str = ''
    decision_id: str = ''


def section_lines(lines: Iterable[tuple[int, str]]) -> Iterator[tuple[int, str, bool]]:
    """Preserve the same Setext section boundaries as the marked task parser."""
    prev, paragraph = 0, False
    for n, line in lines:
        underline = SETEXT_UNDERLINE.fullmatch(line)
        yield n, line, bool(underline and paragraph and prev + 1 == n)
        prev = n
        paragraph = (bool(line.strip()) and not underline and not line.startswith(('    ', '\t'))
                     and not NON_PARAGRAPH.match(line))


HISTORICAL_TITLE = r'(?:REMOVED|RENAMED)[ \t]+Requirements'


@dataclass
class HistoricalDelta:
    """A native operation and its trace metadata; this is never a Rule."""

    rename: bool
    delta_id: str = ''
    decision_id: str = ''
    has_destination: bool = False
    note: str = ''
    notes: set[str] = field(default_factory=set)

    def fields(self, key: str, value: str) -> None:
        self.note = ''
        if key == 'Delta ID' and not self.delta_id and re.fullmatch('DELTA-' + TRACE_ID, value):
            self.delta_id = value
        elif key == 'Decision ID' and not self.decision_id and re.fullmatch('DEC-' + TRACE_ID, value):
            self.decision_id = value
        elif not self.rename and key in ('Reason', 'Migration'):
            self.note = key
            if value:
                self.notes.add(key)
        else:
            raise RuleDiagnostic('delta_fields', first=self.delta_id, second=self.decision_id)

    def trace(self) -> tuple[str, str]:
        if self.rename and not self.has_destination:
            raise RuleDiagnostic('delta_rename_pair', first=self.delta_id)
        if not self.rename and self.notes != {'Reason', 'Migration'}:
            raise RuleDiagnostic('delta_removal_notes', first=self.delta_id)
        if not self.delta_id or not self.decision_id:
            raise RuleDiagnostic('delta_fields', first=self.delta_id, second=self.decision_id)
        return self.delta_id, self.decision_id


def historical_deltas(data: bytes, path: str) -> Iterator[tuple[str, str]]:
    """Join trace metadata to each native REMOVED requirement or RENAMED pair."""
    section = ''
    operation: HistoricalDelta | None = None
    for _, line, setext in section_lines(spec_lines(decode_artifact(data).split('\n'), path)):
        heading = HEADING.match(line)
        if setext or (heading and len(heading[1]) <= 2):
            if operation:
                yield operation.trace()
                operation = None
            section = (heading[2] or '').strip() if heading and len(heading[1]) == 2 and not setext else ''
        elif section == 'REMOVED Requirements' and heading and len(heading[1]) == 3:
            if operation:
                yield operation.trace()
            operation = HistoricalDelta(rename=False) if re.fullmatch(r'Requirement:[ \t]+\S.*', heading[2] or '') else None
        elif section == 'RENAMED Requirements' and RENAME_PREFIX.match(line):
            edge = RENAME_EDGE.fullmatch(line)
            if not edge or not edge[2].strip():
                raise RuleDiagnostic('delta_rename_pair', first=operation.delta_id if operation else '')
            if edge[1] == 'FROM':
                if operation:
                    yield operation.trace()
                operation = HistoricalDelta(rename=True)
            elif not operation or operation.has_destination:
                raise RuleDiagnostic('delta_rename_pair', first=operation.delta_id if operation else '')
            else:
                operation.has_destination = True
        elif section in ('REMOVED Requirements', 'RENAMED Requirements'):
            if meta := DELTA_FIELD.fullmatch(line.rstrip(' \t')):
                if not operation:
                    raise RuleDiagnostic('delta_fields')
                operation.fields(meta[1], meta[2])
            elif operation and operation.note and line.strip() and not line.startswith('**'):
                operation.notes.add(operation.note)
    if operation:
        yield operation.trace()


def requirements(data: bytes, path: str, *, delta: bool, trace: bool = False) -> list[Requirement]:
    """Parse active requirements, limiting deltas to ADDED and MODIFIED sections."""
    result: list[Requirement] = []
    req = None
    scenario = None
    depth = 0
    active, modified = not delta, False
    raw_lines = decode_artifact(data).split('\n')
    previous_line = ''
    for n, line, setext in section_lines(spec_lines(raw_lines, path)):
        if setext:
            # A '-' underline is an H2; its title was the preceding visible line.
            historical = line.lstrip().startswith('-') and re.fullmatch(HISTORICAL_TITLE, previous_line.strip())
            active = not delta and not historical
            req = None
            scenario = None
            continue
        previous_line = line
        where = f'{path}:{n}'
        heading = HEADING.match(line)
        if heading:
            depth = len(heading[1])
            title = (heading[2] or '').strip()
            if depth <= 2:
                if delta:
                    modified = depth == 2 and title == 'MODIFIED Requirements'
                    active = modified or (depth == 2 and title == 'ADDED Requirements')
                else:
                    # Canonical sources need no delta heading. Exclude only an
                    # explicit historical H2 and its children from the rule index.
                    active = depth != 2 or not re.fullmatch(HISTORICAL_TITLE + r'(?:[ \t]+#+)?', title)
            if depth <= 3:
                req = None
                if active and depth == 3 and re.fullmatch(r'Requirement:[ \t]+\S.*', title):
                    anchor = re.search(rf' \{{#({ANCHOR})\}}$', title)
                    # Compare the source heading, with the explicit anchor intact;
                    # display normalization must not make different archive keys equal.
                    raw = raw_lines[n - 1]
                    key = raw[len('### Requirement:'):].strip() if raw.startswith('### Requirement:') else None
                    req = Requirement(where, anchor[1] if anchor else None, key, modified, n)
                    result.append(req)
            if depth <= 4:
                scenario = None
                if req and depth == 4 and title.startswith('Scenario:'):
                    scenario = Scenario(where, title[len('Scenario:'):].strip() or '<unnamed>', n)
                    req.scenario_headings.append(scenario)
            continue
        if not active:
            continue
        if trace and (trace_field := TRACE_FIELD.fullmatch(line.rstrip(' \t'))):
            key, value = trace_field.groups()
            if req is None or depth != 3:
                raise RuleDiagnostic('trace_requirement_section')
            if key == 'Requirement ID' and not req.requirement_id and re.fullmatch('REQ-' + TRACE_ID, value):
                req.requirement_id = value
            elif key == 'Decision ID' and not req.decision_id and re.fullmatch('DEC-' + TRACE_ID, value):
                req.decision_id = value
            else:
                raise RuleDiagnostic('trace_requirement_field', first=req.requirement_id, second=req.decision_id)
            continue
        match = FIELD.fullmatch(line.rstrip(' \t'))
        if not match:
            continue
        key, value = match.groups()
        if req is None or key in ('Rule scenario', 'Rule readiness'):
            raise RuleDiagnostic('field_section', first=key)
        if key == 'Scenario ID':
            if depth != 4 or scenario is None:
                raise RuleDiagnostic('scenario_heading')
            if scenario.id or not re.fullmatch(AC, value) or value in req.scenarios:
                raise ScenarioIdError('scenario_id_invalid_or_duplicate', scenario.line)
            scenario.id = value
            req.scenarios.add(value)
        elif key == 'Decision':
            # Interpret Decision in context after the entire requirement is read.
            req.decisions.append((where, depth, value, n))
        elif depth != 3:
            raise RuleDiagnostic('field_requirement', first=key)
        elif key == 'Rule' and not req.rule and re.fullmatch(BR, value):
            req.rule = value
        elif key == 'Rule reference' and not req.rule and (ref := REFERENCE.fullmatch(value)):
            req.rule = ref[1]
            req.reference = ref[2], ref[3]
        else:
            raise RuleDiagnostic('field_duplicate', first=key)
    for req in result:
        if not req.rule and not req.scenarios:
            for where, _, value, _ in req.decisions:
                if value in DECISIONS:
                    raise RuleDiagnostic('decision_requires_rule')
            continue
        if not req.rule:
            raise RuleDiagnostic('scenario_requires_rule')
        for where, depth, value, line_number in req.decisions:
            if depth != 3:
                raise RuleDiagnostic('field_requirement', first='Decision')
            if req.decision or value not in DECISIONS:
                raise DecisionError(line_number)
            req.decision = value
        if bool(req.decision) == bool(req.reference):
            raise RuleDiagnostic('rule_decision_pair')
        for scenario in req.scenario_headings:
            if not scenario.id:
                raise ScenarioIdError('scenario_id_missing', scenario.line)
    return result


RuleScenario: TypeAlias = tuple[str, str]


@dataclass
class Policy:
    """Task obligations for the material rules declared by the change."""

    links: dict[str, set[RuleScenario]] = field(default_factory=dict)
    blocked: list[str] = field(default_factory=list)

    def result(self) -> dict[str, list[str]]:
        """Project blocked task IDs in stable task order for the CLI report."""
        return {'rule_blocked_tasks': sorted(self.blocked, key=id_key)}

    def evidence(self, record: Mapping[str, object]) -> set[str]:
        """Require exactly the declared rule-scenario pairs as policy test proofs."""
        task = record.get('id')
        if not isinstance(task, str):
            return set()
        pairs = self.links.get(task)
        if not pairs:
            return set()
        proofs = record.get('rule_scenarios')
        if isinstance(proofs, list):
            actual: set[RuleScenario] = set()
            # The list check proves the container; each entry begins as object.
            entries = cast(list[object], proofs)
            if len(entries) != len(pairs):
                raise RuleDiagnostic('rule_evidence', task=task)
            for item in entries:
                if not isinstance(item, dict):
                    break
                proof = cast(Mapping[object, object], item)
                if set(proof) != {'rule', 'scenario', 'proof'} or proof['proof'] != 'policy_test':
                    break
                rule, scenario = proof['rule'], proof['scenario']
                if not isinstance(rule, str) or not isinstance(scenario, str):
                    break
                actual.add((rule, scenario))
            else:
                if actual == pairs:
                    return {'rule_scenarios'}
        raise RuleDiagnostic('rule_evidence', task=task)


def task_fields(plan: str, *, trace: bool = False) -> Iterator[tuple[str, int, str, str]]:
    """Yield top-level rule fields with their task IDs and source line numbers."""
    task = None
    for n, line, setext in section_lines(contract_lines(plan)):
        if match := PLAN_TASK.fullmatch(line):
            task = match[1]
        elif SECTION.match(line) or setext:
            task = None
        if trace and (declaration := marked_field(line, n, task or '', portable=True)) and declaration[0] == 'Trace':
            if task is None:
                raise RuleDiagnostic('trace_task_section')
            yield task, n, *declaration
            continue
        match = FIELD.fullmatch(line.rstrip(' \t'))
        if not match and TASK_FIELD_PREFIX.match(line):
            raise RuleDiagnostic('task_rule_indent', task=task or '')
        if match:
            if not task or match[1] not in ('Rule scenario', 'Rule readiness'):
                raise RuleDiagnostic('field_section', first=match[1], task=task or '')
            yield task, n, match[1], match[2]


def validate(plan: str, boxes: Checkboxes, specs: Mapping[str, bytes],
             load: Callable[[str], bytes], *, spec_prefix: str, baseline_prefix: str | None) -> Policy:
    """Index local and canonical rules, then resolve task obligations or reject the contract."""
    portable = task_contract_version(plan) == 2
    rule_opt_in = plan_marker(plan.encode()) if portable else True
    definitions: dict[str, str] = {}
    ownership: dict[str, str] = {}
    required_pairs: set[RuleScenario] = set()
    anchors: dict[str, dict[str, Requirement]] = {}
    sources: dict[str, list[Requirement]] = {}
    replacements: dict[str, tuple[str, str]] = {}
    used_rules: set[str] = set()
    targets: set[tuple[str, str | None]] = set()
    references: list[tuple[Requirement, tuple[str, str]]] = []
    trace_index: dict[str, str] = {}
    material_traces: dict[str, str] = {}
    trace_owners: dict[RuleScenario, set[str]] = {}

    def register(req: Requirement, local: bool) -> None:
        if not req.reference:
            if req.rule in definitions:
                raise DuplicateRuleError(req.rule, req.line)
            definitions[req.rule] = req.decision
        for ac in req.scenarios:
            if ac in ownership:
                raise RuleDiagnostic('scenario_duplicate', first=ac)
            ownership[ac] = req.rule
            if local:
                required_pairs.add((req.rule, ac))

    # Index local declarations first, so a consumer cannot change the effective
    # rule depending on the order in which spec files are read.
    for path, data in sorted(specs.items()):
        if portable:
            for delta_id, decision_id in historical_deltas(data, path):
                if delta_id in trace_index:
                    raise RuleDiagnostic('delta_duplicate', first=delta_id)
                trace_index[delta_id] = decision_id
        for req in requirements(data, path, delta=True, trace=portable):
            if portable:
                if not req.requirement_id or not req.decision_id or req.requirement_id in trace_index:
                    raise RuleDiagnostic('trace_requirement_field', first=req.requirement_id, second=req.decision_id)
                trace_index[req.requirement_id] = req.decision_id
                if req.rule:
                    material_traces[req.requirement_id] = req.rule
                for ac in req.scenarios:
                    trace_owners.setdefault((req.rule, ac), set()).add(req.requirement_id)
            if not req.rule:
                continue
            used_rules.add(req.rule)
            register(req, True)
            if req.reference:
                references.append((req, req.reference))
            elif req.modified and req.heading and baseline_prefix is not None:
                parts = path.removeprefix(spec_prefix).split('/')
                if len(parts) == 3 and parts[0] == 'specs' and parts[-1] == 'spec.md':
                    replacements[req.rule] = (baseline_prefix + '/'.join(parts), req.heading)

    if used_rules and not rule_opt_in:
        raise RuleDiagnostic('rule_marker', first=min(used_rules))

    for req, (source, anchor) in references:
        if (not exact_path(source) or not source.endswith('.md')
                or any(p.startswith('.') for p in source.split('/'))):
            raise RuleDiagnostic('rule_reference')
        if source not in sources:
            sources[source] = requirements(load(source), source, delta=False)
            index: dict[str, Requirement] = {}
            anchors[source] = index
            for entry in sources[source]:
                if entry.anchor:
                    if entry.anchor in index:
                        raise RuleDiagnostic('rule_reference')
                    index[entry.anchor] = entry
        target = anchors[source].get(anchor)
        if not target or target.reference or target.rule != req.rule:
            raise RuleDiagnostic('rule_reference', first=req.rule)
        targets.add((source, anchor))
        # The active replacement, not its historical definition, owns reused scenario IDs.
        if portable and replacements.get(req.rule) != (source, target.heading):
            for ac in target.scenarios:
                trace_owners.setdefault((req.rule, ac), set()).add(req.requirement_id)

    for source, entries in sources.items():
        for entry in entries:
            if not entry.rule or entry.reference:
                continue
            # The canonical file was still read and bound. Only its replaced
            # obligation (decision/scenario IDs) is omitted from the active index.
            if ((source, entry.anchor) in targets
                    and replacements.get(entry.rule) == (source, entry.heading)):
                continue
            register(entry, False)

    policy = Policy()
    readiness: dict[str, str] = {}
    covered: set[RuleScenario] = set()
    task_traces: dict[str, set[str]] = {}
    for task, _, key, value in task_fields(plan, trace=portable):
        if key == 'Trace':
            trace = TRACE.fullmatch(value)
            if not trace:
                raise RuleDiagnostic('trace_format', task=task)
            target, decision = trace.groups()
            declared = task_traces.setdefault(task, set())
            if trace_index.get(target) != decision or target in declared:
                raise RuleDiagnostic('trace_link', first=target, second=decision, task=task)
            declared.add(target)
        elif key == 'Rule scenario':
            pair = PAIR.fullmatch(value)
            if not pair:
                raise RuleDiagnostic('scenario_format', task=task)
            br, ac = pair.groups()
            if br not in used_rules or br not in definitions or ownership.get(ac) != br:
                raise RuleDiagnostic('scenario_unknown', first=ac, second=br, task=task)
            pairs = policy.links.setdefault(task, set())
            if (br, ac) in pairs:
                raise RuleDiagnostic('scenario_duplicate_rule', task=task)
            pairs.add((br, ac))
            covered.add((br, ac))
        else:
            if task in readiness or value not in ('ready', 'blocked'):
                raise RuleDiagnostic('readiness_format', task=task)
            readiness[task] = value
    if not definitions and rule_opt_in:
        raise RuleDiagnostic('rule_required')
    if missing := sorted(required_pairs - covered):
        raise RuleDiagnostic('scenario_missing', first=missing[0][0], second=missing[0][1])
    if missing := sorted(used_rules - {br for br, _ in covered}):
        raise RuleDiagnostic('rule_missing', first=missing[0])
    for task in sorted(policy.links.keys() | readiness.keys(), key=id_key):
        if task not in policy.links or task not in readiness:
            raise RuleDiagnostic('rule_readiness_missing', task=task)
        if readiness[task] == 'blocked':
            policy.blocked.append(task)
            if boxes[task][0] == 'x':
                raise RuleDiagnostic('rule_blocked_checked', task=task)
        elif any(definitions[br] != 'approved' for br, _ in policy.links[task]):
            raise RuleDiagnostic('rule_readiness_blocked', task=task)
    if portable:
        covered_targets: set[str] = set()
        for task in sorted(boxes, key=id_key):
            traced = task_traces.get(task)
            if not traced:
                raise RuleDiagnostic('trace_required', task=task)
            covered_targets.update(traced)
            linked: set[str] = set()
            for br, ac in sorted(policy.links.get(task, ())):
                matches = traced & trace_owners.get((br, ac), set())
                if not matches:
                    raise RuleDiagnostic('trace_rule_mismatch', first=br, second=ac, task=task)
                linked.update(matches)
            if missing := sorted((traced - linked) & material_traces.keys()):
                raise RuleDiagnostic('trace_rule_required', first=material_traces[missing[0]], second=missing[0], task=task)
        if orphaned := sorted(trace_index.keys() - covered_targets):
            raise RuleDiagnostic('trace_target_orphaned', first=orphaned[0], second=trace_index[orphaned[0]])
    return policy
