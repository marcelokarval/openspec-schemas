"""Parse the declared coverage denominator without expanding its authority."""
from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import stat
import subprocess
import time
from typing import Literal, TypedDict, cast

from task_dag import TaskPlan, content_lines, contract_lines, exact_path


class InvalidCoverage(ValueError):
    """An invalid coverage declaration; never expose source text."""


@dataclass(frozen=True)
class Disposition:
    path: str
    kind: str
    evidence_id: str
    base: str
    before: str
    sha256: str | None
    mode: str | None
    other_path: str | None
    index_oid: str | None
    index_mode: str | None


@dataclass(frozen=True)
class CoverageScope:
    """Normalized, validated paths; inventory is not a grant to write."""

    inventory: tuple[tuple[str, str], ...]
    required_inputs: tuple[str, ...]
    outputs: tuple[tuple[str, Literal['present', 'absent']], ...]
    exclusions: tuple[tuple[str, str], ...]
    dispositions: tuple[Disposition, ...]
    guard_inputs: tuple[str, ...]
    guard_only_inputs: tuple[str, ...]


class CoveragePath(TypedDict):
    path: str
    state: Literal['present', 'absent']
    mode: Literal['100644', '100755', 'absent']
    index_mode: Literal['100644', '100755', 'absent']
    base_mode: Literal['100644', '100755', '120000', 'absent']
    head_mode: Literal['100644', '100755', '120000', 'absent']


@dataclass(frozen=True)
class CoverageResult:
    """Bounded, scoped observations and the bytes incorporated in identity."""

    state: Literal['planned', 'complete', 'incomplete', 'indeterminate']
    fingerprint: bytes
    paths: tuple[CoveragePath, ...]
    source_digests: tuple[tuple[str, str], ...]


def _fields(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise InvalidCoverage()
    data = cast(dict[object, object], value)
    if not all(isinstance(key, str) for key in data):
        raise InvalidCoverage()
    return cast(dict[str, object], data)


def _items(value: object) -> list[object]:
    if not isinstance(value, list):
        raise InvalidCoverage()
    items = cast(list[object], value)
    if len(items) > 512:
        raise InvalidCoverage()
    return items


def _object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise InvalidCoverage()
        result[key] = value
    return result


def _path(value: object) -> str:
    if not isinstance(value, str) or not exact_path(value):
        raise InvalidCoverage()
    return value


def has_coverage_section(text: str) -> bool:
    """Recognize visible coverage metadata in already normalized Markdown."""
    return any(line.strip() == '## Candidate coverage' for _, line in content_lines(text))


def coverage_fields(text: str) -> dict[str, object] | None:
    """Decode one visible section without treating its declarations as authority."""
    if not has_coverage_section(text):
        return None
    visible = list(contract_lines(text))
    headers = [number for number, line in visible if line.strip() == '## Candidate coverage']
    if not headers:
        return None
    if len(headers) != 1:
        raise InvalidCoverage()
    lines = text.split('\n')
    start = headers[0]
    while start < len(lines) and not lines[start].strip():
        start += 1
    if start == len(lines) or lines[start] != '```json':
        raise InvalidCoverage()
    end = start + 1
    while end < len(lines) and lines[end] != '```':
        end += 1
    if end == len(lines):
        raise InvalidCoverage()
    next_heading = next((number for number, line in visible
                         if number > headers[0] and line.startswith('#')), len(lines) + 1)
    if any(line.strip() for line in lines[end + 1:next_heading - 1]):
        raise InvalidCoverage()
    raw = cast(object, json.loads('\n'.join(lines[start + 1:end]), object_pairs_hook=_object_pairs))
    fields = _fields(raw)
    if set(fields) != {'version', 'slices'} or type(fields['version']) is not int or fields['version'] != 1:
        raise InvalidCoverage()
    return fields


def requested_inputs(text: str) -> set[str]:
    """Extract selectors only; callers must resolve them before granting binding."""
    fields = coverage_fields(text)
    if fields is None:
        return set()
    return {_path(value) for item in _items(fields['slices'])
            for value in _items(_fields(item).get('required_inputs'))}


def parse_scope(text: str, tasks: TaskPlan, *, bound_inputs: Collection[str] = ()) -> CoverageScope | None:
    """Read exactly one visible section and validate claims and literal boundaries."""
    fields = coverage_fields(text)
    if fields is None:
        return None
    slices = _items(fields['slices'])
    if not slices:
        raise InvalidCoverage()
    inventory: list[tuple[str, str]] = []
    inputs: list[str] = []
    declared_inputs: set[str] = set()
    guard_inputs: list[str] = []
    outputs: dict[str, Literal['present', 'absent']] = {}
    exclusions: dict[str, str] = {}
    dispositions: dict[str, Disposition] = {}
    ids: set[str] = set()
    used_tasks: set[str] = set()
    for item in slices:
        entry = _fields(item)
        required = {'id', 'task_ids', 'inventory', 'required_inputs', 'outputs', 'exclusions'}
        if set(entry) not in (required, required | {'dispositions'}):
            raise InvalidCoverage()
        name = entry['id']
        if not isinstance(name, str) or not name or len(name) > 128 or name in ids:
            raise InvalidCoverage()
        ids.add(name)
        task_ids = _items(entry['task_ids'])
        if not task_ids or not all(isinstance(task, str) and task in tasks for task in task_ids):
            raise InvalidCoverage()
        slice_tasks = cast(list[str], task_ids)
        if len(set(slice_tasks)) != len(slice_tasks) or used_tasks.intersection(slice_tasks):
            raise InvalidCoverage()
        used_tasks.update(slice_tasks)
        boundaries: list[tuple[str, str]] = []
        for raw_boundary in _items(entry['inventory']):
            boundary = _fields(raw_boundary)
            if set(boundary) != {'path', 'kind'} or boundary['kind'] not in ('file', 'directory'):
                raise InvalidCoverage()
            boundaries.append((_path(boundary['path']), cast(str, boundary['kind'])))
        if not boundaries or len(set(boundaries)) != len(boundaries):
            raise InvalidCoverage()
        inventory.extend(boundaries)

        def within(path: str) -> bool:
            return any(path == root or (kind == 'directory' and path.startswith(root + '/'))
                       for root, kind in boundaries)

        slice_inputs = [_path(value) for value in _items(entry['required_inputs'])]
        declared_inputs.update(slice_inputs)
        if (len(set(slice_inputs)) != len(slice_inputs)
                or not all(within(path) or path in bound_inputs for path in slice_inputs)):
            raise InvalidCoverage()
        inputs.extend(path for path in slice_inputs if path not in bound_inputs)
        guard_inputs.extend(path for path in slice_inputs if path in bound_inputs and within(path))
        slice_outputs: set[str] = set()
        for raw_output in _items(entry['outputs']):
            output = _fields(raw_output)
            if set(output) != {'path', 'state'} or output['state'] not in ('present', 'absent'):
                raise InvalidCoverage()
            path = _path(output['path'])
            if not within(path) or path in outputs:
                raise InvalidCoverage()
            outputs[path] = output['state']
            slice_outputs.add(path)
        if slice_outputs != {path for task in slice_tasks for path in tasks[task].writes}:
            raise InvalidCoverage()
        for raw_exclusion in _items(entry['exclusions']):
            exclusion = _fields(raw_exclusion)
            if set(exclusion) != {'path', 'reason'}:
                raise InvalidCoverage()
            path, reason = _path(exclusion['path']), exclusion['reason']
            if not within(path) or not isinstance(reason, str) or not reason.strip() or path in exclusions:
                raise InvalidCoverage()
            exclusions[path] = reason
        for raw_disposition in _items(entry.get('dispositions', [])):
            record = _fields(raw_disposition)
            required_fields = {'path', 'kind', 'evidence_id', 'base', 'before', 'sha256', 'mode'}
            if not required_fields <= set(record) or set(record) - required_fields - {
                    'other_path', 'index_oid', 'index_mode'}:
                raise InvalidCoverage()
            path, kind = _path(record['path']), record['kind']
            evidence, base, before = record['evidence_id'], record['base'], record['before']
            digest, mode = record['sha256'], record['mode']
            if (not within(path) or path in dispositions
                    or kind not in ('addition', 'deletion', 'rename_within', 'rename_in',
                                    'rename_out', 'excluded', 'ownership')
                    or not isinstance(evidence, str)
                    or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', evidence)
                    or not isinstance(base, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', base)
                    or before not in ('present', 'absent')
                    or (digest is not None and (not isinstance(digest, str)
                                                or not re.fullmatch(r'[0-9a-f]{64}', digest)))
                    or mode not in (None, '100644', '100755')
                    or (kind != 'excluded' and ((digest is None) != (mode is None)))
                    or (kind == 'excluded' and digest is not None)):
                raise InvalidCoverage()
            other = _path(record['other_path']) if 'other_path' in record else None
            index_oid, index_mode = record.get('index_oid'), record.get('index_mode')
            if ((index_oid is None) != (index_mode is None)
                    or (index_oid is not None and (not isinstance(index_oid, str)
                        or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', index_oid)))
                    or index_mode not in (None, '100644', '100755')
                    or (index_oid is not None and kind != 'ownership')):
                raise InvalidCoverage()
            if (kind == 'rename_within') != (other is not None):
                raise InvalidCoverage()
            if other is not None and (not within(other) or other == path):
                raise InvalidCoverage()
            if kind == 'addition' and (before != 'absent' or path not in slice_outputs
                                       or outputs[path] != 'present'):
                raise InvalidCoverage()
            if kind == 'deletion' and (before != 'present' or path not in slice_outputs
                                       or outputs[path] != 'absent'):
                raise InvalidCoverage()
            if kind == 'rename_in' and (before != 'absent' or path not in slice_outputs
                                        or outputs[path] != 'present'):
                raise InvalidCoverage()
            if kind == 'rename_out' and (before != 'present' or path not in slice_outputs
                                         or outputs[path] != 'absent'):
                raise InvalidCoverage()
            if kind == 'rename_within' and (before != 'present' or path not in slice_outputs
                                            or outputs[path] != 'absent' or other not in slice_outputs
                                            or outputs.get(other) != 'present'):
                raise InvalidCoverage()
            if kind == 'excluded' and path not in exclusions:
                raise InvalidCoverage()
            if kind != 'excluded' and path not in slice_outputs and path not in slice_inputs:
                raise InvalidCoverage()
            dispositions[path] = Disposition(path, cast(str, kind), evidence, base, cast(str, before),
                                              digest, cast(str | None, mode), other,
                                              index_oid, cast(str | None, index_mode))
    if any(task.writes and task_id not in used_tasks for task_id, task in tasks.items()):
        raise InvalidCoverage()
    def overlaps(left: set[str], right: set[str]) -> bool:
        from task_dag import path_prefixes
        return (bool(left & right)
                or any(any(prefix in right for prefix in path_prefixes(path)) for path in left)
                or any(any(prefix in left for prefix in path_prefixes(path)) for path in right))

    if overlaps(declared_inputs | set(bound_inputs), set(outputs) | set(exclusions)) or set(exclusions) & set(outputs):
        raise InvalidCoverage()
    if any(item.other_path in dispositions for item in dispositions.values() if item.other_path is not None):
        raise InvalidCoverage()
    return CoverageScope(tuple(sorted(inventory)), tuple(sorted(inputs)),
                         tuple(sorted(outputs.items())), tuple(sorted(exclusions.items())),
                         tuple(dispositions[path] for path in sorted(dispositions)),
                         tuple(sorted(set(guard_inputs))),
                         tuple(sorted(declared_inputs.intersection(bound_inputs).difference(guard_inputs))))


def declared_omissions(scope: CoverageScope, manifest: Mapping[str, str]) -> list[tuple[str, str | None]]:
    """Find declarations absent from, or inconsistent with, the manifest."""
    omissions: list[tuple[str, str | None]] = [
        ('omitted', path) for path, state in scope.outputs if manifest.get(path) != state]
    omissions.extend(('omitted', path) for path in scope.required_inputs if manifest.get(path) != 'present')
    return omissions


class InventoryUncertain(Exception):
    """A bounded inventory or stable file observation could not be proven."""


def assert_local_repository(root: Path) -> None:
    """Reject Git metadata layouts that could require external object/config reads."""
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        git_fd = os.open('.git', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
        try:
            config_fd = os.open('config', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=git_fd)
            try:
                before = os.fstat(config_fd)
                if not stat.S_ISREG(before.st_mode) or before.st_size > 1024 * 1024:
                    raise InventoryUncertain()
                env = {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LC_ALL': 'C',
                       'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
                       'GIT_ALLOW_PROTOCOL': '', 'GIT_TERMINAL_PROMPT': '0'}
                result = subprocess.run(
                    ['/usr/bin/git', 'config', '--no-includes', '--file', f'/proc/self/fd/{config_fd}',
                     '--null', '--list'], cwd='/', env=env, pass_fds=(config_fd,),
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
                after = os.fstat(config_fd)
                if (result.returncode or len(result.stdout) > 2 * 1024 * 1024
                        or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                        != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
                    raise InventoryUncertain()
                for entry in result.stdout.split(b'\0'):
                    key = entry.partition(b'\n')[0].lower()
                    if (key.startswith((b'include.', b'includeif.'))
                            or key in (b'extensions.partialclone', b'extensions.worktreeconfig',
                                       b'core.attributesfile', b'core.excludesfile', b'core.worktree')
                            or (key.startswith(b'remote.') and key.endswith((b'.promisor', b'.partialclonefilter')))):
                        raise InventoryUncertain()
            finally:
                os.close(config_fd)
            objects_fd = os.open('objects', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=git_fd)
            try:
                for name in ('info', 'pack'):
                    try:
                        directory = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=objects_fd)
                    except FileNotFoundError:
                        continue
                    try:
                        with os.scandir(directory) as entries:
                            for count, item in enumerate(entries, 1):
                                if (count > 4096 or (name == 'info' and item.name in
                                        ('alternates', 'http-alternates')) or
                                        (name == 'pack' and item.name.endswith('.promisor'))):
                                    raise InventoryUncertain()
                    finally:
                        os.close(directory)
            finally:
                os.close(objects_fd)
        finally:
            os.close(git_fd)
    except (OSError, subprocess.TimeoutExpired):
        raise InventoryUncertain() from None
    finally:
        os.close(root_fd)


def _git(root: Path, args: list[str], *, pathspec_magic: bool = False) -> bytes:
    """Bound the time and bytes of a read-only Git query before parsing output."""
    env = {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LC_ALL': 'C',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_REPLACE_OBJECTS': '1',
           'GIT_NO_LAZY_FETCH': '1', 'GIT_TERMINAL_PROMPT': '0', 'GIT_ALLOW_PROTOCOL': ''}
    proc = subprocess.Popen(['git', *([] if pathspec_magic else ['--literal-pathspecs']), '-C', str(root),
                             '-c', 'core.fsmonitor=false', *args], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env)
    if proc.stdout is None:
        proc.kill()
        proc.wait()
        raise InventoryUncertain()
    result = bytearray()
    deadline = time.monotonic() + 5
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise InventoryUncertain()
                chunk = os.read(proc.stdout.fileno(), 65536)
                if not chunk:
                    break
                result.extend(chunk)
                if len(result) > 1024 * 1024:
                    raise InventoryUncertain()
        if proc.wait(timeout=max(0.01, deadline - time.monotonic())):
            raise InventoryUncertain()
        return bytes(result)
    except (OSError, subprocess.TimeoutExpired):
        raise InventoryUncertain() from None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()


def _split_paths(data: bytes) -> set[str]:
    if data and not data.endswith(b'\0'):
        raise InventoryUncertain()
    try:
        paths = {item.decode('utf-8') for item in data.split(b'\0') if item}
    except UnicodeError:
        raise InventoryUncertain() from None
    if len(paths) > 4096 or any(not exact_path(path) for path in paths):
        raise InventoryUncertain()
    return paths


def _observe(root: Path, path: str) -> bytes:
    """Bind type, owner-execute mode and bytes through no-follow descriptors."""
    parts = path.split('/')
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = nxt
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > 4 * 1024 * 1024:
                raise InventoryUncertain()
            data = bytearray()
            while len(data) <= before.st_size:
                chunk = os.read(fd, min(65536, before.st_size + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
            after = os.fstat(fd)

            def fields(value: os.stat_result) -> tuple[int, int, int, int, int, int]:
                return (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                        value.st_mtime_ns, value.st_ctime_ns)

            if len(data) != before.st_size or fields(before) != fields(after):
                raise InventoryUncertain()
            mode = b'100755' if before.st_mode & stat.S_IXUSR else b'100644'
            return b'present\0' + mode + b'\0' + hashlib.sha256(data).digest()
        finally:
            os.close(fd)
    except FileNotFoundError:
        return b'absent'
    except OSError:
        raise InventoryUncertain() from None
    finally:
        os.close(directory)


def _observe_excluded_mode(root: Path, path: str) -> str | None:
    """Observe excluded file type/mode without reading its bytes."""
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        parts = path.split('/')
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = nxt
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            first = os.fstat(fd)
            last = os.fstat(fd)
            if (not stat.S_ISREG(first.st_mode)
                    or (first.st_dev, first.st_ino, first.st_mode) != (last.st_dev, last.st_ino, last.st_mode)):
                raise InventoryUncertain()
            return '100755' if first.st_mode & stat.S_IXUSR else '100644'
        finally:
            os.close(fd)
    except FileNotFoundError:
        return None
    except OSError:
        raise InventoryUncertain() from None
    finally:
        os.close(directory)


def _filesystem_inventory(root: Path, scope: CoverageScope) -> bytes:
    """Enumerate only declared literal worktree boundaries without ignore files."""
    found: set[str] = set()
    directories = 0
    deadline = time.monotonic() + 5

    def visit(directory: int, prefix: str) -> None:
        nonlocal directories
        directories += 1
        if directories > 512 or time.monotonic() > deadline:
            raise InventoryUncertain()
        with os.scandir(directory) as entries:
            for count, entry in enumerate(entries, 1):
                name = entry.name
                path = prefix + '/' + name
                if count > 4096 or name == '.git' or not exact_path(path):
                    raise InventoryUncertain()
                info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                    try:
                        visit(child, path)
                    finally:
                        os.close(child)
                else:
                    found.add(path)
                    if len(found) > 4096:
                        raise InventoryUncertain()

    try:
        for boundary, kind in scope.inventory:
            directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                parts = boundary.split('/')
                for part in parts[:-1]:
                    nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                    os.close(directory)
                    directory = nxt
                if kind == 'directory':
                    child = os.open(parts[-1], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                    try:
                        visit(child, boundary)
                    finally:
                        os.close(child)
                else:
                    info = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
                    if not stat.S_ISREG(info.st_mode):
                        raise InventoryUncertain()
                    found.add(boundary)
            except FileNotFoundError:
                continue
            finally:
                os.close(directory)
    except OSError:
        raise InventoryUncertain() from None
    return b''.join(path.encode('utf-8') + b'\0' for path in sorted(found))


def inventory_fingerprint(root: Path, base: str, head: str, scope: CoverageScope,
                          *, retrospective_path: str, planned: bool = False) -> CoverageResult:
    """Prove a conservative tracked-file subset; reject unsupported inventory states."""
    if len(scope.inventory) > 128:
        raise InventoryUncertain()
    relevant = {path for path, _ in scope.outputs} | set(scope.required_inputs) | set(scope.guard_inputs)
    if len(relevant) > 512:
        raise InventoryUncertain()
    excluded = {path for path, _ in scope.exclusions}
    if len(excluded) > 512 or len(scope.dispositions) > 512:
        raise InventoryUncertain()

    def bounded_git(args: list[str]) -> bytes:
        records: set[bytes] = set()
        for path, kind in scope.inventory:
            patterns = [':(top,literal)' + path]
            if kind == 'file':
                patterns.append(':(top,exclude,glob)' + path + '/**')
            data = _git(root, [*args, '--', *patterns], pathspec_magic=True)
            if data and not data.endswith(b'\0'):
                raise InventoryUncertain()
            records.update(item for item in data.split(b'\0') if item)
            if len(records) > 4096 or sum(len(item) + 1 for item in records) > 1024 * 1024:
                raise InventoryUncertain()
        return b''.join(item + b'\0' for item in sorted(records))

    def snapshot() -> tuple[bytes, ...]:
        common = ['diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--name-only', '-z']
        filesystem = _filesystem_inventory(root, scope)
        return (
            bounded_git([*common, base, head]),
            bounded_git([*common, '--cached', head]),
            filesystem,
            bounded_git(['ls-files', '--stage', '-z']),
            bounded_git([*common, '--diff-filter=AD', base, head]),
            bounded_git([*common, '--diff-filter=AD', '--cached', head]),
            _git(root, ['rev-parse', '--verify', 'HEAD^{commit}']),
        )

    first = snapshot()
    git_changes = _split_paths(first[0]) | _split_paths(first[1])
    changed = git_changes | _split_paths(first[2])
    if changed - relevant - excluded:
        raise InventoryUncertain()
    # An addition/deletion can be one side of an out-of-boundary rename; no
    # scan outside these literal bounds is authorized to determine pairing.
    if first[6].strip() != head.encode('ascii'):
        raise InventoryUncertain()
    index: dict[str, str] = {}
    indexed_paths: set[str] = set()
    for record in first[3].split(b'\0'):
        if not record:
            continue
        try:
            metadata, raw_path = record.split(b'\t', 1)
            mode, oid, stage = metadata.decode('ascii').split(' ')
            path = raw_path.decode('utf-8')
        except (ValueError, UnicodeError):
            raise InventoryUncertain() from None
        indexed_paths.add(path)
        if path not in relevant and path not in excluded:
            # We cannot establish ownership or worktree state for this tracked
            # entry without accounting for it explicitly.
            raise InventoryUncertain()
        if path in relevant:
            if mode not in ('100644', '100755') or stage != '0' or path in index:
                raise InventoryUncertain()
            index[path] = mode + ' ' + oid

    approved_additions: set[str] = set()
    approved_deletions: set[str] = set()
    bound_observations: dict[str, bytes] = {}
    excluded_dispositions = {item.path for item in scope.dispositions if item.kind == 'excluded'}
    if excluded_dispositions != excluded:
        raise InventoryUncertain()
    for disposition in scope.dispositions:
        if disposition.base != base or disposition.kind not in (
                'addition', 'deletion', 'rename_within', 'rename_in', 'rename_out', 'excluded', 'ownership'):
            raise InventoryUncertain()
        tree = _git(root, ['ls-tree', '--full-tree', '-z', base, '--', disposition.path])
        if disposition.kind == 'excluded':
            if (disposition.before == 'absent') != (not tree):
                raise InventoryUncertain()
            if tree:
                try:
                    meta, tree_path = tree.removesuffix(b'\0').split(b'\t', 1)
                    tree_mode, tree_kind, _ = meta.split(b' ')
                    if (not tree.endswith(b'\0') or tree_path != disposition.path.encode('utf-8')
                            or tree_mode not in (b'100644', b'100755') or tree_kind != b'blob'):
                        raise InventoryUncertain()
                except ValueError:
                    raise InventoryUncertain() from None
            excluded_mode = _observe_excluded_mode(root, disposition.path)
            # A post-candidate report may appear in the worktree at this exact
            # excluded path, regardless of boundary kind. Even intent-to-add
            # leaves an index entry, although the cached diff may be empty.
            new_retrospective = (disposition.path == retrospective_path
                                 and disposition.before == 'absent' and disposition.mode is None)
            if new_retrospective:
                if retrospective_path in indexed_paths or retrospective_path in git_changes:
                    raise InventoryUncertain()
            elif excluded_mode != disposition.mode:
                raise InventoryUncertain()
            continue
        if disposition.kind in ('addition', 'rename_in') and tree:
            raise InventoryUncertain()
        if disposition.kind in ('deletion', 'rename_within', 'rename_out', 'ownership'):
            if disposition.before != 'present':
                raise InventoryUncertain()
            try:
                meta, tree_path = tree.removesuffix(b'\0').split(b'\t', 1)
                mode, kind, _ = meta.split(b' ')
                if (not tree.endswith(b'\0') or tree_path != disposition.path.encode('utf-8')
                        or mode not in (b'100644', b'100755') or kind != b'blob'):
                    raise InventoryUncertain()
            except ValueError:
                raise InventoryUncertain() from None
        observed = _observe(root, disposition.path)
        if disposition.kind == 'ownership':
            if observed == b'absent' or disposition.sha256 is None or disposition.mode is None:
                raise InventoryUncertain()
            state, mode, digest = observed.split(b'\0', 2)
            if (state != b'present' or disposition.sha256 != digest.hex()
                    or disposition.mode != mode.decode('ascii')):
                raise InventoryUncertain()
            bound_observations[disposition.path] = observed
            continue
        incoming = disposition.kind in ('addition', 'rename_in', 'rename_within')
        outgoing = disposition.kind in ('deletion', 'rename_within', 'rename_out')
        if disposition.kind == 'rename_within':
            other = disposition.other_path
            if other is None or observed != b'absent':
                raise InventoryUncertain()
            if _git(root, ['ls-tree', '--full-tree', '-z', base, '--', other]):
                raise InventoryUncertain()
            bound_observations[disposition.path] = observed
            incoming_path = other
            observed = _observe(root, other)
        else:
            incoming_path = disposition.path
        if observed == b'absent':
            if disposition.sha256 is not None or disposition.mode is not None:
                raise InventoryUncertain()
        elif incoming or disposition.sha256 is not None:
            state, mode, digest = observed.split(b'\0', 2)
            if (state != b'present' or disposition.sha256 != digest.hex()
                    or disposition.mode != mode.decode('ascii')):
                raise InventoryUncertain()
        bound_observations[incoming_path] = observed
        if incoming:
            approved_additions.add(incoming_path)
        if outgoing:
            approved_deletions.add(disposition.path)
    if any(_split_paths(data) - excluded - approved_additions - approved_deletions for data in first[4:6]):
        raise InventoryUncertain()
    if _split_paths(first[2]) - indexed_paths - excluded - approved_additions:
        raise InventoryUncertain()
    for disposition in scope.dispositions:
        if disposition.kind == 'ownership':
            if (disposition.index_oid is None or disposition.index_mode is None
                    or index.get(disposition.path) != disposition.index_mode + ' ' + disposition.index_oid):
                raise InventoryUncertain()

    def historical_mode(revision: str, path: str) -> Literal['100644', '100755', '120000', 'absent']:
        tree = _git(root, ['ls-tree', '--full-tree', '-z', revision, '--', path])
        if not tree:
            return 'absent'
        try:
            metadata, raw_path = tree.removesuffix(b'\0').split(b'\t', 1)
            mode, kind, _ = metadata.split(b' ')
            if (not tree.endswith(b'\0') or raw_path != path.encode('utf-8') or kind != b'blob'
                    or mode not in (b'100644', b'100755', b'120000')):
                raise InventoryUncertain()
            return cast(Literal['100644', '100755', '120000'], mode.decode('ascii'))
        except (ValueError, UnicodeError):
            raise InventoryUncertain() from None

    observations: list[tuple[str, str, str]] = []
    evidence: list[CoveragePath] = []
    source_digests: list[tuple[str, str]] = []
    for path in sorted(relevant):
        observation = _observe(root, path)
        if path in bound_observations and observation != bound_observations[path]:
            raise InventoryUncertain()
        if (dict(scope.outputs).get(path) == 'absent' and observation == b'absent'
                and path in index and path not in approved_deletions):
            raise InventoryUncertain()
        if (path not in index and observation != b'absent'
                and path not in approved_additions):
            # Git's ordinary untracked listing omits ignored files. A present
            # non-indexed path is not qualified until its provenance is resolved.
            raise InventoryUncertain()
        observations.append((path, index.get(path, 'absent'), observation.hex()))
        observed_mode: Literal['100644', '100755', 'absent'] = 'absent'
        observed_state: Literal['present', 'absent'] = 'absent'
        if observation != b'absent':
            observed_state = 'present'
            observed_mode = cast(Literal['100644', '100755'], observation.split(b'\0', 2)[1].decode('ascii'))
            source_digests.append((path, observation.split(b'\0', 2)[2].hex()))
        index_mode = cast(Literal['100644', '100755', 'absent'], index.get(path, 'absent').split(' ', 1)[0])
        base_mode, head_mode = historical_mode(base, path), historical_mode(head, path)
        evidence.append({'path': path, 'state': observed_state, 'mode': observed_mode, 'index_mode': index_mode,
                         'base_mode': base_mode, 'head_mode': head_mode})
    second = snapshot()
    if first != second:
        raise InventoryUncertain()
    fingerprint = json.dumps(observations, separators=(',', ':'), ensure_ascii=True).encode()
    return CoverageResult('planned' if planned else 'complete', fingerprint, tuple(evidence), tuple(source_digests))
