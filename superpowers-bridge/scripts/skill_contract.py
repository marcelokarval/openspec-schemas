"""Resolve plan references against local policy, never against project-provided roots."""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import os
from pathlib import Path
import re
import stat
from typing import TypeAlias

ROLES = frozenset(('executor', 'reviewer', 'qa'))
NAME = re.compile(r'global:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*')
Registry: TypeAlias = dict[str, tuple[str, frozenset[str]]]


def read_local(parts: tuple[str, ...]) -> bytes:
    """Bound reads and refuse indirect files at every component under HOME."""
    directory = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open(Path.home(), directory)
    try:
        for component in parts[:-1]:
            child = os.open(component, directory, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 4194304:
                raise ValueError('invalid skill document')
            data = os.read(fd, info.st_size + 1)
            if len(data) != info.st_size:
                raise ValueError('changed skill document')
            return data
        finally:
            os.close(fd)
    finally:
        os.close(parent)


def library_root() -> tuple[str, ...]:
    """Read only the operator's direct, owner-controlled root selection."""
    directory = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open(Path.home(), directory)
    try:
        for component in ('.config', 'openspec'):
            child = os.open(component, directory, dir_fd=parent)
            os.close(parent)
            parent = child
        try:
            fd = os.open('bridge-library-root', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        except FileNotFoundError:
            return ('.agents',)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_mode & 0o022 or not 0 < info.st_size <= 4096):
                raise ValueError('invalid library root control')
            data = os.read(fd, info.st_size + 1)
            if len(data) != info.st_size:
                raise ValueError('changed library root control')
        finally:
            os.close(fd)
    finally:
        os.close(parent)
    try:
        value = data.decode('ascii').removesuffix('\n')
    except UnicodeError as error:
        raise ValueError('invalid library root control') from error
    parts = value.split('/')
    if any(not re.fullmatch(r'[A-Za-z0-9_.-]+', part)
           or part in ('.', '..', '.agents.remove') for part in parts):
        raise ValueError('invalid library root control')
    return tuple(parts)


def registry() -> Registry:
    rows: Registry = {}
    data = read_local(('.config', 'openspec', 'bridge-skills.tsv'))
    try:
        lines = data.decode('utf-8').splitlines()
    except UnicodeError as error:
        raise ValueError('bridge-skills.tsv: expected UTF-8') from error
    for number, line in enumerate(lines, 1):
        where = f'bridge-skills.tsv:{number}'
        fields = line.split('\t')
        if len(fields) != 3:
            raise ValueError(where + ': expected three tab-separated fields')
        key, digest, allowed = fields
        if not NAME.fullmatch(key):
            raise ValueError(where + ': invalid global skill ID')
        if key in rows:
            raise ValueError(f'{where}: duplicate skill ID ({key})')
        if not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError(f'{where}: invalid document pin ({key})')
        roles = frozenset(allowed.split(',')) if allowed != 'disabled' else frozenset[str]()
        if not roles <= ROLES:
            raise ValueError(f'{where}: invalid roles ({key})')
        rows[key] = digest, roles
    return rows


def validate(assignments: Mapping[str, Mapping[str, tuple[str, ...]]]) -> None:
    rows: Registry | None = None
    root: tuple[str, ...] = ()
    checked: set[str] = set()
    for task_id, by_role in assignments.items():
        if frozenset(by_role) != ROLES:
            raise ValueError(f'task {task_id}: expected executor, reviewer and qa')
        for role, keys in by_role.items():
            where = f'task {task_id}: skills {role}'
            if len(keys) != len(set(keys)):
                raise ValueError(where + ': duplicate reference')
            for key in keys:
                if not NAME.fullmatch(key):
                    raise ValueError(where + ': invalid origin or path')
                if rows is None:
                    try:
                        rows = registry()
                        root = library_root()
                    except ValueError as error:
                        raise ValueError(f'{where}: invalid local policy: {error}') from error
                    except (OSError, RuntimeError) as error:
                        raise ValueError(where + ': invalid or missing local policy') from error
                if key not in rows:
                    raise ValueError(where + ': unregistered skill')
                digest, roles = rows[key]
                if role not in roles:
                    raise ValueError(where + ': unavailable for role')
                if key not in checked:
                    try:
                        data = read_local((*root, 'skills', *key.removeprefix('global:').split('/'), 'SKILL.md'))
                    except (ValueError, OSError, RuntimeError) as error:
                        raise ValueError(where + ': missing, indirect or unreadable skill') from error
                    if hashlib.sha256(data).hexdigest() != digest:
                        raise ValueError(where + ': skill differs from trusted origin')
                    checked.add(key)
