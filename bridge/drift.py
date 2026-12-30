"""Drift reporting for CI and private inventories (Python standard library only).

    python3 bridge/drift.py status < inventory.json

The private input is a JSON object keyed by component. Each row can specify
installed, reviewed, detected, qualified, compatibility, and migration as
strings or null. Omitted facts are unknown. Status only renders the input;
it does not look up, publish, install, or promote anything.

CI uses `detect openspec`, `detect superpowers`, and `report`. The report exits
0 for a complete check with schema validation passed, 1 for schema breakage,
or 2 for incomplete evidence. An optional qualified pair is supplied explicitly
by CI; neither the review pins nor a schema-only pass establish that pair.
"""

from dataclasses import dataclass
from html import escape
import json
import os
from pathlib import Path
import re
import sys
from typing import cast


def version(value: object, *, tagged: bool = False) -> str | None:
    prefix = 'v' if tagged else ''
    if isinstance(value, str) and re.fullmatch(rf'{prefix}[0-9]+\.[0-9]+\.[0-9]+', value):
        return value
    return None


def json_object(value: object) -> dict[object, object]:
    if not isinstance(value, dict):
        raise ValueError('expected a JSON object')
    return cast(dict[object, object], value)


def detect(component: str, response: str) -> int:
    if component == 'openspec':
        detected = version(response.strip())
    else:
        try:
            release = json_object(cast(object, json.loads(response)))
            detected = version(release.get('tag_name'), tagged=True)
        except ValueError:
            detected = None
    if detected is None:
        print(f'Lookup failed: no usable {component} version', file=sys.stderr)
        return 1
    print(detected)
    return 0


@dataclass(frozen=True)
class Status:
    component: str
    installed: str | None
    reviewed: str | None
    detected: str | None
    qualified: str | None
    compatibility: str | None
    migration: str | None

    @property
    def drifted(self) -> bool:
        return self.detected is not None and self.reviewed is not None and self.detected != self.reviewed

    def row(self) -> str:
        def cell(value: str | None, *, code: bool = False) -> str:
            if not value:
                return 'unknown'
            value = escape(value).replace('|', '&#124;').replace('`', '&#96;')
            return f'`{value}`' if code else value

        parts = [
            cell(self.component),
            *(cell(value, code=True) for value in (
                self.installed, self.reviewed, self.detected, self.qualified,
            )),
            cell(self.compatibility),
            cell(self.migration),
        ]
        return '| ' + ' | '.join(parts) + ' |'


def table(rows: list[Status]) -> str:
    return '\n'.join([
        '| Component | Installed | Reviewed | Latest detected | Latest qualified | Compatibility | Migration |',
        '|---|---|---|---|---|---|---|',
        *(row.row() for row in rows),
    ])


def local_status(source: str) -> str:
    def text(value: object) -> str | None:
        if value is None:
            return None
        if isinstance(value, str) and value and len(value.splitlines()) == 1 and value == value.strip():
            return value
        raise ValueError('inventory facts must be non-empty single-line strings or null')

    inventory = json_object(cast(object, json.loads(source)))
    rows: list[Status] = []
    for key, value in inventory.items():
        component = text(key)
        if component is None:
            raise ValueError('inventory component name is required')
        facts = json_object(value)
        rows.append(Status(
            component, text(facts.get('installed')), text(facts.get('reviewed')),
            text(facts.get('detected')), text(facts.get('qualified')),
            text(facts.get('compatibility')), text(facts.get('migration')),
        ))
    return table(rows)


def public_report() -> int:
    env = os.environ
    openspec = version(env.get('OPENSPEC_LATEST'))
    superpowers = version(env.get('SUPERPOWERS_LATEST'), tagged=True)
    pinned_openspec = version(env.get('OPENSPEC_PINNED'))
    pinned_superpowers = version(env.get('SUPERPOWERS_PINNED'), tagged=True)
    qualified_openspec = version(env.get('QUALIFIED_OPENSPEC'))
    qualified_superpowers = version(env.get('QUALIFIED_SUPERPOWERS'), tagged=True)
    if qualified_openspec is None or qualified_superpowers is None:
        qualified_openspec = qualified_superpowers = None

    validation = env.get('VALIDATE_OUTCOME')
    compatibility = {'success': 'passed', 'failure': 'failed'}.get(validation or '', 'unknown')

    def migration(latest: str | None, reviewed: str | None) -> str:
        if latest is None or reviewed is None:
            return 'unknown'
        return 'review required' if latest != reviewed else 'no version drift'

    rows = [
        Status(
            'OpenSpec CLI', openspec if env.get('OPENSPEC_INSTALL') == 'success' else None,
            pinned_openspec, openspec, qualified_openspec, compatibility,
            'investigate breakage' if compatibility == 'failed' else migration(openspec, pinned_openspec),
        ),
        Status(
            'Superpowers', None, pinned_superpowers, superpowers, qualified_superpowers, None,
            migration(superpowers, pinned_superpowers),
        ),
    ]
    drifted = any(row.drifted for row in rows)
    missing = [row.component for row in rows if row.detected is None]
    pins_missing = any(row.reviewed is None for row in rows)
    lines = [
        '## Upstream version check',
        '',
        table(rows),
        '',
        f'Compatibility: {compatibility} (schema validation against detected OpenSpec only).',
        'Latest qualified versions are reviewed evidence, not inferred from pins or this schema check.',
    ]
    if drifted:
        lines.append('Drift detected. Review upstream changes and test compatibility before promoting pins.')
    if missing:
        lines.append(f'Lookup failed: {", ".join(missing)}. Latest version is unknown.')
    if pins_missing:
        lines.append('Source-review targets are missing or invalid.')
    if compatibility == 'unknown':
        lines.append('No schema validation result (lookup, install or setup did not complete).')
    summary = '\n'.join(lines) + '\n'
    print(summary, end='')
    with Path(env['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as stream:
        _ = stream.write(summary)
    with Path(env['GITHUB_OUTPUT']).open('a', encoding='utf-8') as stream:
        notice = 'true' if drifted or compatibility == 'failed' else 'false'
        _ = stream.write(f'notice={notice}\nsummary<<BRIDGE_DRIFT_SUMMARY\n{summary}BRIDGE_DRIFT_SUMMARY\n')
    if compatibility == 'failed':
        return 1
    if missing or pins_missing or compatibility != 'passed':
        return 2
    return 0


def main(args: list[str]) -> int:
    match args:
        case ['detect', ('openspec' | 'superpowers') as component]:
            return detect(component, sys.stdin.read())
        case ['report']:
            return public_report()
        case ['status']:
            try:
                print(local_status(sys.stdin.read()))
            except ValueError as error:
                print(f'Invalid inventory: {error}', file=sys.stderr)
                return 2
            return 0
        case ['--help'] | ['-h']:
            print(__doc__)
            return 0
        case _:
            print('Usage: drift.py {status|report|detect openspec|detect superpowers}', file=sys.stderr)
            return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
