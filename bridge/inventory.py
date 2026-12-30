"""Compare caller-supplied inventory metadata without accessing sources."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal, TypedDict, TypeGuard


Disposition = Literal["equal", "diverged", "local-only", "missing", "private", "unreadable", "ambiguous"]
Reason = Literal[
    "duplicate-path", "invalid-availability", "invalid-metadata", "invalid-path",
    "possible-private", "stale-evidence", "unclassified", "unknown-owner", "unreadable",
]

_SEGMENT = r"[a-zA-Z0-9_.+-]+"
_LABEL = re.compile(rf"{_SEGMENT}(?:/{_SEGMENT})*")
# A systemd template suffix is valid in a path, not in an evidence identifier.
_PATH_SEGMENT = rf"{_SEGMENT}(?:@\.{_SEGMENT})?"
_PATH = re.compile(rf"{_PATH_SEGMENT}(?:/{_PATH_SEGMENT})*")
_CONTENT_ID = re.compile(r"[a-f0-9]{64}")
_MODE = re.compile(r"100[0-7]{3}|120000|160000")


@dataclass(frozen=True, kw_only=True, slots=True)
class SourceEntry:
    """One observation at a caller-approved, portable logical path."""

    path: str
    revision: str | None = None
    content_id: str | None = None
    mode: str | None = None
    owner: str | None = None
    consumer: str | None = None
    classification: str = "unclassified"
    availability: str = "present"
    fresh: bool = False


class PublicEvidence(TypedDict):
    revision: str
    content_id: str
    mode: str
    owner: str
    consumer: str
    classification: Literal["redistributable"]
    availability: Literal["present"]


class PathDisposition(TypedDict):
    path: str | None
    disposition: Disposition
    promotion: Literal["blocked", "review-required"]
    reasons: list[Reason]
    reference: PublicEvidence | None
    observed: PublicEvidence | None


class SourceMap(TypedDict):
    paths: list[PathDisposition]
    totals: dict[Disposition, int]
    comparison_complete: bool


def _public_label(value: str | None, pattern: re.Pattern[str] = _LABEL) -> TypeGuard[str]:
    return (
        value is not None
        and pattern.fullmatch(value) is not None
        and not any(part in {".", ".."} for part in value.split("/"))
    )


def _evidence(entry: SourceEntry) -> tuple[PublicEvidence | None, list[Reason]]:
    reasons: list[Reason] = []
    if entry.classification == "possible-private":
        reasons.append("possible-private")
    if entry.availability == "unreadable":
        reasons.append("unreadable")
    if reasons or entry.availability == "missing":
        return None, reasons
    if entry.availability != "present":
        return None, ["invalid-availability"]

    if entry.classification != "redistributable":
        reasons.append("unclassified")
    if entry.fresh is not True:
        reasons.append("stale-evidence")
    owner = entry.owner
    if not _public_label(owner):
        reasons.append("unknown-owner")

    revision, consumer, content_id, mode = entry.revision, entry.consumer, entry.content_id, entry.mode
    if (
        not _public_label(revision) or not _public_label(consumer)
        or content_id is None or _CONTENT_ID.fullmatch(content_id) is None
        or mode is None or _MODE.fullmatch(mode) is None
    ):
        reasons.append("invalid-metadata")
        return None, reasons
    if reasons or owner is None:
        return None, reasons
    return {
        "revision": revision,
        "content_id": content_id,
        "mode": mode,
        "owner": owner,
        "consumer": consumer,
        "classification": "redistributable",
        "availability": "present",
    }, []


def _group(entries: Iterable[SourceEntry]) -> dict[str, list[SourceEntry]]:
    by_path: dict[str, list[SourceEntry]] = {}
    for entry in entries:
        by_path.setdefault(entry.path, []).append(entry)
    return by_path


def _side(entries: list[SourceEntry]) -> tuple[PublicEvidence | None, list[Reason]]:
    if not entries:
        return None, []
    if len(entries) == 1:
        return _evidence(entries[0])
    reasons: list[Reason] = ["duplicate-path"]
    for entry in entries:
        _, entry_reasons = _evidence(entry)
        reasons.extend(entry_reasons)
    return None, reasons


def _compare_path(path: str, reference: list[SourceEntry], observed: list[SourceEntry]) -> PathDisposition:
    left, left_reasons = _side(reference)
    right, right_reasons = _side(observed)
    reasons = set(left_reasons + right_reasons)
    if any(entry.availability == "missing" and entry.fresh is not True for entry in reference):
        reasons.add("stale-evidence")
    public_path = path if _public_label(path, _PATH) else None
    if public_path is None:
        reasons.add("invalid-path")

    disposition: Disposition
    if "possible-private" in reasons:
        disposition = "private"
    elif "unreadable" in reasons:
        disposition = "unreadable"
    elif reasons:
        disposition = "ambiguous"
    elif right is None:
        disposition = "missing"
    elif left is None:
        disposition = "local-only"
    elif (left["content_id"], left["mode"]) != (right["content_id"], right["mode"]):
        disposition = "diverged"
    else:
        disposition = "equal"

    return {
        "path": public_path,
        "disposition": disposition,
        "promotion": "blocked" if reasons or disposition == "missing" else "review-required",
        "reasons": sorted(reasons),
        "reference": None if reasons else left,
        "observed": None if reasons else right,
    }


def compare_inventories(
    reference: Iterable[SourceEntry], observed: Iterable[SourceEntry],
) -> SourceMap:
    """Return one JSON-ready row per logical path; never authorize promotion."""
    left, right = _group(reference), _group(observed)
    totals: dict[Disposition, int] = {
        "equal": 0, "diverged": 0, "local-only": 0, "missing": 0,
        "private": 0, "unreadable": 0, "ambiguous": 0,
    }
    paths: list[PathDisposition] = []
    for path in sorted(left.keys() | right.keys()):
        row = _compare_path(path, left.get(path, []), right.get(path, []))
        totals[row["disposition"]] += 1
        paths.append(row)
    return {
        "paths": paths,
        "totals": totals,
        "comparison_complete": bool(paths) and all(row["promotion"] != "blocked" for row in paths),
    }
