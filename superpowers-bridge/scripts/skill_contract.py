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


def registry() -> Registry:
    rows: Registry = {}
    for line in read_local(('.config', 'openspec', 'bridge-skills.tsv')).decode('utf-8').splitlines():
        key, digest, allowed = line.split('\t')
        roles = frozenset(allowed.split(',')) if allowed != 'disabled' else frozenset[str]()
        if (not NAME.fullmatch(key) or key in rows or not re.fullmatch('[0-9a-f]{64}', digest)
                or not roles <= ROLES):
            raise ValueError('invalid skill policy')
        rows[key] = digest, roles
    return rows


def validate(assignments: Mapping[str, Mapping[str, tuple[str, ...]]]) -> None:
    rows: Registry | None = None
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
                    except (ValueError, OSError, RuntimeError) as error:
                        raise ValueError(where + ': invalid or missing local policy') from error
                if key not in rows:
                    raise ValueError(where + ': unregistered skill')
                digest, roles = rows[key]
                if role not in roles:
                    raise ValueError(where + ': unavailable for role')
                if key not in checked:
                    try:
                        data = read_local(('.agents', 'skills', *key.removeprefix('global:').split('/'), 'SKILL.md'))
                    except (ValueError, OSError, RuntimeError) as error:
                        raise ValueError(where + ': missing, indirect or unreadable skill') from error
                    if hashlib.sha256(data).hexdigest() != digest:
                        raise ValueError(where + ': skill differs from trusted origin')
                    checked.add(key)
