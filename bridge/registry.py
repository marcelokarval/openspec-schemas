"""Reproduce reviewed global skill pins and check a separately bound destination.

The caller supplies independently observed library revisions and trusted reviewed
pins; this module does not inspect Git, consult the catalog, or infer trust from
either directory. It returns proposed bytes only and never installs or executes
anything. Passing a destination's artifacts as its own trust source is not a
valid verification workflow.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import cast

_ROLE_ORDER = ("executor", "reviewer", "qa")
_ROLES = frozenset(_ROLE_ORDER)
_ID = re.compile(r"global:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
_REVISION = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
_SHA256 = re.compile(r"[a-f0-9]{64}")
_RESOURCE = re.compile(r"(?!\.{1,2}(?:/|$))[A-Za-z0-9_.+-]+(?:/(?!\.{1,2}(?:/|$))[A-Za-z0-9_.+-]+)*")
_MAX_BYTES = 4 * 1024 * 1024
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK

type _Rows = dict[str, tuple[str, frozenset[str]]]


@dataclass(frozen=True)
class LibraryBinding:
    """Trusted caller mapping to a skill root and its independently observed revision."""

    root: Path
    revision: str


@dataclass(frozen=True)
class ReviewedSkill:
    """Approved facts for one skill, including every source-relative resource."""

    id: str
    skill_sha256: str
    resources: Mapping[str, str]
    allowed_roles: frozenset[str]


@dataclass(frozen=True)
class RegistryArtifacts:
    """Installable legacy TSV and version 1 JSON dependency manifest, as bytes."""

    tsv: bytes
    manifest: bytes


def _revision(binding: LibraryBinding, expected: str, where: str) -> None:
    if not _REVISION.fullmatch(expected) or not _REVISION.fullmatch(binding.revision):
        raise ValueError(f"{where}: invalid-revision")
    if binding.revision != expected:
        raise ValueError(f"{where}: revision-mismatch")


def _path_error(error: OSError, where: str, component: str, detail: str = "") -> ValueError:
    if error.errno in (errno.ELOOP, errno.ENOTDIR):
        reason = "indirect"
    elif error.errno == errno.ENOENT:
        reason = "missing"
    else:
        reason = "unreadable"
    return ValueError(f"{where}: {reason}-{component}{detail}")


def _open_root(root: Path, where: str) -> int:
    if root.anchor != "/" or ".." in root.parts:
        raise ValueError(f"{where}: invalid-root")
    parent = os.open("/", _DIRECTORY)
    try:
        for part in root.parts[1:]:
            child = os.open(part, _DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
    except OSError as error:
        os.close(parent)
        raise _path_error(error, where, "root") from error
    return parent


def _check_file(
    root_fd: int, path: str, expected: str, *, where: str, key: str, component: str,
) -> None:
    parts = path.split("/")
    detail = f" ({key}: {path})"
    parent = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, _DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
        with os.fdopen(os.open(parts[-1], _FILE, dir_fd=parent), "rb") as stream:
            initial = os.fstat(stream.fileno())
            if (not stat.S_ISREG(initial.st_mode) or initial.st_size > _MAX_BYTES
                    or (component == "document" and initial.st_size == 0)):
                raise ValueError(f"{where}: invalid-{component}{detail}")
            data = stream.read(initial.st_size + 1)
            final = os.fstat(stream.fileno())
            if (len(data) != initial.st_size
                    or (initial.st_mtime_ns, initial.st_ctime_ns) != (final.st_mtime_ns, final.st_ctime_ns)):
                raise ValueError(f"{where}: changed-during-read-{component}{detail}")
    except OSError as error:
        raise _path_error(error, where, component, detail) from error
    finally:
        os.close(parent)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{where}: {component}-drift{detail}")


def _check_skill(
    root_fd: int, skill_id: str, document: str, resources: Mapping[str, str], where: str,
) -> None:
    path = skill_id.removeprefix("global:") + "/SKILL.md"
    _check_file(root_fd, path, document, where=where, key=skill_id, component="document")
    for path in sorted(resources):
        _check_file(root_fd, path, resources[path], where=where, key=skill_id, component="resource")


def _resource_pins(pins: Mapping[str, str] | Mapping[object, object], skill_id: str) -> dict[str, str]:
    validated: dict[str, str] = {}
    for path, digest in pins.items():
        if not isinstance(path, str) or len(path) > 512 or not _RESOURCE.fullmatch(path):
            raise ValueError(f"invalid-resource-path ({skill_id})")
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise ValueError(f"invalid-resource-pin ({skill_id}: {path})")
        validated[path] = digest
    return validated


def _read_tsv(tsv: bytes, where: str) -> _Rows:
    if not 0 < len(tsv) <= _MAX_BYTES:
        raise ValueError(f"{where}: invalid-tsv-size")
    try:
        lines = tsv.decode("utf-8").splitlines()
    except UnicodeError as error:
        raise ValueError(f"{where}: invalid-tsv-encoding") from error
    rows: _Rows = {}
    for number, line in enumerate(lines, 1):
        fields = line.split("\t")
        if len(fields) != 3:
            raise ValueError(f"{where}:{number}: expected-three-fields")
        skill_id, digest, text_roles = fields
        if not _ID.fullmatch(skill_id):
            raise ValueError(f"{where}:{number}: invalid-global-id")
        if skill_id in rows:
            raise ValueError(f"{where}:{number}: duplicate-id ({skill_id})")
        if not _SHA256.fullmatch(digest):
            raise ValueError(f"{where}:{number}: invalid-document-pin ({skill_id})")
        roles = frozenset(text_roles.split(",")) if text_roles != "disabled" else frozenset[str]()
        if not roles <= _ROLES:
            raise ValueError(f"{where}:{number}: invalid-roles ({skill_id})")
        rows[skill_id] = (digest, roles)
    return rows


def _match_ids(expected: Mapping[str, object], actual: Mapping[str, object], reason: str) -> None:
    missing = sorted(expected.keys() - actual.keys())
    extra = actual.keys() - expected.keys()
    if missing:
        raise ValueError(f"{reason}: missing ({missing[0]})")
    if extra:
        # An unrecognized ID may not have passed the grammar check.
        raise ValueError(f"{reason}: unexpected ID")


def _build(
    source: LibraryBinding, reviewed_revision: str, skills: Iterable[ReviewedSkill],
    role_policy: Mapping[str, frozenset[str]], legacy: _Rows | None,
) -> RegistryArtifacts:
    _revision(source, reviewed_revision, "reviewed source")
    rows: _Rows = {}
    resources: dict[str, dict[str, str]] = {}
    for skill in skills:
        key = skill.id
        if not _ID.fullmatch(key):
            raise ValueError("reviewed source: invalid-global-id")
        if key in rows:
            raise ValueError(f"reviewed source: duplicate-id ({key})")
        if not _SHA256.fullmatch(skill.skill_sha256):
            raise ValueError(f"reviewed source: invalid-document-pin ({key})")
        if not skill.allowed_roles <= _ROLES:
            raise ValueError(f"reviewed source: invalid-roles ({key})")
        rows[key] = skill.skill_sha256, skill.allowed_roles
        # Snapshot the reviewed metadata before checking any mutable files.
        resources[key] = _resource_pins(skill.resources, key)
    if not rows:
        raise ValueError("reviewed source: empty-registry")
    _match_ids(rows, role_policy, "role-policy-id-mismatch")
    if legacy is not None:
        _match_ids(rows, legacy, "legacy-id-mismatch")
    tsv_lines: list[str] = []
    root_fd = _open_root(source.root, "reviewed source")
    try:
        for key in sorted(rows):
            digest, allowed = rows[key]
            requested = role_policy[key]
            if not requested <= allowed:
                raise ValueError(f"role-expansion ({key})")
            if legacy is not None:
                old_digest, old_roles = legacy[key]
                if old_digest != digest:
                    raise ValueError(f"legacy-document-pin-mismatch ({key})")
                requested &= old_roles
            _check_skill(root_fd, key, digest, resources[key], "reviewed source")
            roles = ",".join(role for role in _ROLE_ORDER if role in requested) or "disabled"
            tsv_lines.append(f"{key}\t{digest}\t{roles}\n")
    finally:
        os.close(root_fd)
    tsv = "".join(tsv_lines).encode("utf-8")
    manifest = {
        "origin": "global",
        "registry_sha256": hashlib.sha256(tsv).hexdigest(),
        "resources": resources,
        "revision": reviewed_revision,
        "version": 1,
    }
    encoded = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    if max(len(tsv), len(encoded)) > _MAX_BYTES:
        raise ValueError("reviewed source: registry-too-large")
    return RegistryArtifacts(tsv, encoded)


def generate_registry(
    source: LibraryBinding, *, reviewed_revision: str, skills: Iterable[ReviewedSkill],
    role_policy: Mapping[str, frozenset[str]],
) -> RegistryArtifacts:
    """Render reviewed pins after checking the source; never compute new pins from it."""
    return _build(source, reviewed_revision, skills, role_policy, None)


def migrate_legacy_registry(
    legacy_tsv: bytes, source: LibraryBinding, *, reviewed_revision: str,
    skills: Iterable[ReviewedSkill], role_policy: Mapping[str, frozenset[str]],
) -> RegistryArtifacts:
    """Require identical reviewed IDs and document pins; retain legacy role denials."""
    return _build(source, reviewed_revision, skills, role_policy, _read_tsv(legacy_tsv, "legacy TSV"))


def _no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("duplicate-manifest-key")
        values[key] = value
    return values


def _object(value: object) -> dict[object, object]:
    if not isinstance(value, dict):
        raise ValueError("invalid-manifest")
    return cast(dict[object, object], value)


def _manifest(artifacts: RegistryArtifacts, rows: _Rows) -> tuple[str, dict[str, dict[str, str]]]:
    if not 0 < len(artifacts.manifest) <= _MAX_BYTES:
        raise ValueError("invalid-manifest-size")
    try:
        decoded = cast(object, json.loads(artifacts.manifest.decode("utf-8"), object_pairs_hook=_no_duplicates))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("invalid-manifest") from error
    manifest = _object(decoded)
    version = manifest.get("version")
    if type(version) is not int or version != 1:
        raise ValueError("unsupported-manifest-version")
    if manifest.keys() != {"version", "origin", "revision", "registry_sha256", "resources"}:
        raise ValueError("invalid-manifest-fields")
    revision = manifest["revision"]
    if (manifest["origin"] != "global"
            or not isinstance(revision, str) or not _REVISION.fullmatch(revision)):
        raise ValueError("invalid-manifest-source")
    if manifest["registry_sha256"] != hashlib.sha256(artifacts.tsv).hexdigest():
        raise ValueError("manifest-tsv-mismatch")
    raw = _object(manifest["resources"])
    if raw.keys() != rows.keys():
        raise ValueError("manifest-tsv-id-mismatch")
    return revision, {key: _resource_pins(_object(raw[key]), key) for key in rows}


def validate_destination(
    destination: LibraryBinding, deployed: RegistryArtifacts, *, trusted: RegistryArtifacts,
    skill_id: str, role: str,
) -> None:
    """Verify one requested role and its exact skill/resource bytes before use.

    The caller must retain the reviewed pair independently from the deployed
    pair, with an independently resolved destination binding. Nothing here
    confers permission to load or execute the verified skill.
    """
    rows = _read_tsv(deployed.tsv, "deployed TSV")
    revision, resources = _manifest(deployed, rows)
    if deployed.tsv != trusted.tsv:
        raise ValueError("tsv-differs-from-reviewed")
    if deployed.manifest != trusted.manifest:
        raise ValueError("manifest-differs-from-reviewed")
    _revision(destination, revision, "destination")
    if not _ID.fullmatch(skill_id):
        raise ValueError("destination: invalid-global-id")
    if role not in _ROLES:
        raise ValueError("destination: invalid-role")
    if skill_id not in rows:
        raise ValueError(f"destination: unregistered-skill ({skill_id})")
    digest, allowed = rows[skill_id]
    if role not in allowed:
        raise ValueError(f"destination: role-unavailable ({skill_id}: {role})")
    root_fd = _open_root(destination.root, "destination")
    try:
        _check_skill(root_fd, skill_id, digest, resources[skill_id], "destination")
    finally:
        os.close(root_fd)
