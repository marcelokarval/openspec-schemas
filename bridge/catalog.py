"""Read external catalog metadata without loading skills or granting trust."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
import json
from math import isfinite
from pathlib import Path
import re
from typing import Literal, Protocol, TypeGuard, TypedDict, cast
import unicodedata

from bridge.config import ConfigError, EffectiveConfig


type SearchMode = Literal["lexical", "semantic"]
type EntryStatus = Literal["active", "disabled", "ineligible"]
type _Kind = Literal["lookup", "detail"]
type _Schema = dict[str, object]

_ID = re.compile(r"[a-z][a-z0-9-]{0,63}:[A-Za-z0-9_+][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_+][A-Za-z0-9_.+-]*)*")
_REVISION = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


class CatalogSummary(TypedDict):
    id: str
    short_description: str
    status: EntryStatus
    aliases: dict[str, list[str]]
    positive_triggers: dict[str, list[str]]
    negative_triggers: dict[str, list[str]]


class CatalogPins(TypedDict):
    skill_sha256: str
    resources: dict[str, str]


class CatalogDetail(TypedDict):
    id: str
    pins: CatalogPins | None
    short_description: str | None
    long_description: str | None
    phases: list[str] | None
    roles: list[str] | None
    dependencies: list[str] | None
    tools: list[str] | None
    cost: int | None
    status: EntryStatus | None
    quality_evidence: list[str] | None
    host_compatibility: list[str] | None


@dataclass(frozen=True)
class CatalogSource:
    origin: str
    root: Path
    catalog: Path


class CatalogProvider(Protocol):
    """Read metadata for the supplied source, or return None if unavailable."""

    def lookup(
        self, source: CatalogSource, *, query: str, mode: SearchMode, language: str,
    ) -> Mapping[str, object] | None: ...

    def detail(self, source: CatalogSource, *, skill_id: str) -> Mapping[str, object] | None: ...


@dataclass(frozen=True)
class CatalogIssue:
    origin: str
    code: str


@dataclass(frozen=True)
class CatalogCandidate:
    origin: str
    revision: str
    summary: CatalogSummary
    reasons: tuple[str, ...]
    matched_positive: tuple[str, ...]
    matched_negative: tuple[str, ...]


@dataclass(frozen=True)
class LookupResult:
    candidates: tuple[CatalogCandidate, ...]
    issues: tuple[CatalogIssue, ...]
    authorized: Literal[False] = field(default=False, init=False)


@dataclass(frozen=True)
class DetailResult:
    status: Literal["available", "unavailable", "ineligible"]
    reason: str | None
    origin: str | None = None
    revision: str | None = None
    metadata: CatalogDetail | None = None
    missing_fields: tuple[str, ...] = ()
    authorized: Literal[False] = field(default=False, init=False)


class _Unavailable(Exception):
    pass


def _is_json_number(value: object) -> TypeGuard[int | float]:
    return type(value) is int or (type(value) is float and isfinite(value))


def _matches(value: object, schema: _Schema, definitions: dict[str, _Schema]) -> bool:
    """Evaluate the assertions used by this package's closed JSON contract."""
    if "$ref" in schema:
        return _matches(value, definitions[cast(str, schema["$ref"]).removeprefix("#/$defs/")], definitions)
    if "anyOf" in schema:
        return any(_matches(value, choice, definitions) for choice in cast(list[_Schema], schema["anyOf"]))
    if "const" in schema:
        constant = schema["const"]
        if _is_json_number(constant):
            return _is_json_number(value) and value == constant
        return type(value) is type(constant) and value == constant
    if "enum" in schema:
        return value in cast(list[str], schema["enum"])
    match schema["type"]:
        case "null":
            return value is None
        case "integer":
            return (
                _is_json_number(value)
                and (not isinstance(value, float) or value.is_integer())
                and value >= cast(int, schema["minimum"])
            )
        case "string":
            return (
                isinstance(value, str)
                and cast(int, schema.get("minLength", 0)) <= len(value) <= cast(int, schema.get("maxLength", len(value)))
                and ("pattern" not in schema or re.fullmatch(cast(str, schema["pattern"]), value) is not None)
            )
        case "array":
            if not isinstance(value, list):
                return False
            entries = cast(list[object], value)
            return len(entries) <= cast(int, schema["maxItems"]) and all(
                _matches(entry, cast(_Schema, schema["items"]), definitions) for entry in entries
            )
        case "object":
            if not isinstance(value, dict):
                return False
            fields = cast(dict[object, object], value)
            if len(fields) > cast(int, schema.get("maxProperties", len(fields))):
                return False
            if not all(key in fields for key in cast(list[str], schema.get("required", []))):
                return False
            properties = cast(dict[str, _Schema], schema.get("properties", {}))
            names = cast(_Schema | None, schema.get("propertyNames"))
            additional = cast(_Schema | Literal[False], schema["additionalProperties"])
            for key, item in fields.items():
                if not isinstance(key, str) or (names is not None and not _matches(key, names, definitions)):
                    return False
                rule = properties.get(key, additional)
                if not isinstance(rule, dict) or not _matches(item, rule, definitions):
                    return False
            return True
        case _:
            raise ValueError("unsupported catalog schema assertion")


def _direct_path(path: Path) -> None:
    try:
        if ".." in path.parts or path.resolve(strict=True) != path:
            raise _Unavailable("unsafe-location")
    except (OSError, RuntimeError, ValueError) as exc:
        raise _Unavailable("location-unavailable") from exc


def _words(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", unicodedata.normalize("NFC", text.casefold())))


def _triggers(
    words: tuple[str, ...], localized: Mapping[str, list[str]], language: str,
) -> tuple[str, ...]:
    hits: list[str] = []
    for tag, phrases in localized.items():
        if tag.casefold() != language.casefold():
            continue
        for phrase in phrases:
            tokens = _words(phrase)
            if tokens and any(words[i : i + len(tokens)] == tokens for i in range(len(words) - len(tokens) + 1)):
                hits.append(phrase)
    return tuple(hits)


class Catalog:
    """Resolve metadata via separately supplied, user-owned bindings."""

    def __init__(
        self, config: EffectiveConfig, *, user_locations: Mapping[str, Path],
        user_revisions: Mapping[str, str], providers: Mapping[str, CatalogProvider],
    ) -> None:
        self._config = config
        sources = cast(tuple[Mapping[str, str], ...], config.get("skills.sources"))
        self._sources = {origin["id"]: origin for origin in sources}
        languages = cast(tuple[str, ...], config.get("skills.discovery.languages"))
        self._languages = {language.casefold(): language for language in languages}
        self._locations = dict(user_locations)
        self._revisions = dict(user_revisions)
        self._providers = dict(providers)
        path = Path(__file__).with_name("catalog.schema.json")
        schema = cast(_Schema, json.loads(path.read_text(encoding="utf-8")))
        self._definitions = cast(dict[str, _Schema], schema["$defs"])

    def _binding(self, origin: str) -> tuple[CatalogSource, str, CatalogProvider]:
        entry = self._sources[origin]
        try:
            root = self._config.resolve_location(entry["location"], user_locations=self._locations)
            catalog = self._config.resolve_location(entry["catalog"], user_locations=self._locations)
        except ConfigError as exc:
            raise _Unavailable(exc.code) from exc
        _direct_path(root)
        _direct_path(catalog)
        if not root.is_dir() or not (catalog.is_dir() or catalog.is_file()):
            raise _Unavailable("location-unavailable")
        revision = self._revisions.get(origin)
        if revision is None or not _REVISION.fullmatch(revision):
            raise _Unavailable("unbound-revision")
        provider = self._providers.get(entry["catalog"])
        if provider is None:
            raise _Unavailable("provider-unavailable")
        return CatalogSource(origin, root, catalog), revision, provider

    def _entries(
        self, response: Mapping[str, object] | None, kind: _Kind, origin: str, revision: str,
    ) -> list[dict[str, object]]:
        if response is None:
            raise _Unavailable("provider-unavailable")
        version = response.get("version")
        if _is_json_number(version) and version != 1:
            raise _Unavailable("unsupported-version")
        if not _matches(dict(response), self._definitions[kind], self._definitions):
            raise _Unavailable("malformed-response")
        if (response["origin"], response["revision"]) != (origin, revision):
            raise _Unavailable("source-mismatch")
        entries = cast(list[dict[str, object]], response["entries"])
        if any(cast(str, item["id"]).partition(":")[0] != origin for item in entries):
            raise _Unavailable("source-mismatch")
        entries = deepcopy(entries)
        if kind == "detail":
            for item in entries:
                if isinstance(cost := item["cost"], float):
                    item["cost"] = int(cost)
        return entries

    def lookup(self, query: str, *, mode: SearchMode, language: str) -> LookupResult:
        """Forward one lookup mode; report candidates without selecting any."""
        configured = self._languages.get(language.casefold())
        if configured is None:
            raise ValueError("language-not-configured")
        if mode not in ("lexical", "semantic"):
            raise ValueError("unsupported-search-mode")
        rows: list[tuple[str, str, CatalogSummary]] = []
        issues: list[CatalogIssue] = []
        for origin in sorted(self._sources):
            try:
                source, revision, provider = self._binding(origin)
                response = provider.lookup(source, query=query, mode=mode, language=configured)
                summaries = cast(list[CatalogSummary], self._entries(response, "lookup", origin, revision))
            except _Unavailable as exc:
                issues.append(CatalogIssue(origin, str(exc)))
            else:
                rows.extend((origin, revision, summary) for summary in summaries)
        counts = Counter(summary["id"] for _, _, summary in rows)
        by_name: defaultdict[str, set[str]] = defaultdict(set)
        for skill_id in counts:
            by_name[skill_id.split(":", 1)[1].rsplit("/", 1)[-1]].add(skill_id)
        words = _words(query)
        candidates: list[CatalogCandidate] = []
        for origin, revision, summary in rows:
            skill_id = summary["id"]
            reasons: list[str] = []
            if counts[skill_id] > 1:
                reasons.append("duplicate-id")
            if len(by_name[skill_id.split(":", 1)[1].rsplit("/", 1)[-1]]) > 1:
                reasons.append("ambiguous-name")
            if summary["status"] != "active":
                reasons.append(summary["status"])
            positive = _triggers(words, summary["positive_triggers"], configured)
            negative = _triggers(words, summary["negative_triggers"], configured)
            if negative:
                reasons.append("negative-trigger")
            candidates.append(CatalogCandidate(origin, revision, summary, tuple(reasons), positive, negative))
        return LookupResult(tuple(candidates), tuple(issues))

    def detail(self, skill_id: str) -> DetailResult:
        """Read a single qualified ID without opening its skill or dependencies."""
        if not _ID.fullmatch(skill_id):
            return DetailResult("unavailable", "qualified-id-required")
        origin = skill_id.partition(":")[0]
        if origin not in self._sources:
            return DetailResult("ineligible", "origin-ineligible", origin)
        try:
            source, revision, provider = self._binding(origin)
            response = provider.detail(source, skill_id=skill_id)
            entries = cast(list[CatalogDetail], self._entries(response, "detail", origin, revision))
        except _Unavailable as exc:
            return DetailResult("unavailable", str(exc), origin)
        if any(entry["id"] != skill_id for entry in entries):
            return DetailResult("unavailable", "id-mismatch", origin, revision)
        if len(entries) > 1:
            return DetailResult("ineligible", "duplicate-id", origin, revision)
        if not entries:
            return DetailResult("unavailable", "not-found", origin, revision)
        metadata = entries[0]
        missing = tuple(name for name in CatalogDetail.__annotations__ if metadata.get(name) is None)
        status = metadata["status"]
        if status in ("disabled", "ineligible"):
            return DetailResult("ineligible", status, origin, revision, metadata, missing)
        if missing:
            return DetailResult("unavailable", "metadata-unavailable", origin, revision, metadata, missing)
        return DetailResult("available", None, origin, revision, metadata)
