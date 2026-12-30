"""Resolve portable Bridge configuration without discovering local policy or permissions.

The caller supplies already selected layers as text. V1 YAML accepts block
mappings, single-line flow mappings/sequences, plain identifiers, decimal
integers, booleans and JSON-style double quotes. It does not accept aliases,
tags, merge keys, block sequences/scalars, directives or multiple documents.
The bundled JSON Schema validates each layer; authority checks apply on merge.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import cast


class Layer(StrEnum):
    DEFAULTS = "defaults"
    USER = "user"
    HOST_PROFILE = "host-profile"
    PROJECT = "project"
    CHANGE = "change"
    SELECTION = "selection"


class ArtifactMode(StrEnum):
    OPENSPEC_MANAGED = "openspec-managed"
    STANDALONE = "standalone"
    IMPORT = "import"


class ConfigError(ValueError):
    """A safe diagnostic: never includes raw inputs or private source paths."""

    def __init__(
        self, source: Layer, field: str, code: str, *,
        authority: Layer | None = None, line: int | None = None,
    ) -> None:
        self.source = source
        self.field = field
        self.code = code
        self.authority = authority
        self.line = line
        scope = f"{source}:{line}" if line is not None else source
        owner = f" (authority: {authority})" if authority is not None else ""
        super().__init__(f"{scope}: {field}: {code}{owner}")


type Scalar = str | int | bool
type Node = Scalar | list[Node] | dict[str, Node]
type ConfigValue = Scalar | tuple[ConfigValue, ...] | Mapping[str, ConfigValue]

_CONFIG = Path(__file__).resolve().parents[1] / "configuration"
_MAX_BYTES = 65_536
_MAX_DEPTH = 16
_MAX_ITEMS = 128
_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
_PLAIN = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*|0|[1-9][0-9]{0,8}")
_QUOTED = re.compile(r'"(?:[^"\\\x00-\x1f]|\\.)*"')
_MODE = "bridge.artifacts.mode"
_SOURCES = "skills.sources"
_LOCKS = "policy.locked_fields"
_ROLES = "policy.allowed_roles"
_ALLOW = "policy.allowed_origins"
_DENY = "policy.denied_origins"
_OBSERVE = "evidence.observe_model"
_PERMISSIONS = frozenset({
    "bridge.artifacts.standalone.allowed", "bridge.artifacts.import.allowed",
    "skills.selection.allow_none", "skills.selection.allow_emergent_discovery",
    "skills.context.resolve_on_demand",
})


@dataclass(frozen=True)
class EffectiveConfig:
    """Read-only values keyed by dotted schema paths and their owning layers.

    Constraints report contributing layers in precedence order; preferences
    report only the winner. Absent ``policy.allowed_origins`` means no allow
    list has been declared, not that any origin is trusted.
    """

    values: Mapping[str, ConfigValue]
    provenance: Mapping[str, tuple[Layer, ...]]
    artifact_mode: ArtifactMode

    def get(self, field: str) -> ConfigValue | None:
        return self.values.get(field)

    def resolve_location(self, locator: str, *, user_locations: Mapping[str, Path]) -> Path:
        """Look up a currently enabled logical locator in a trusted user map."""
        sources = cast(tuple[Mapping[str, ConfigValue], ...], self.values[_SOURCES])
        location = user_locations.get(locator) if any(
            locator in (entry["location"], entry["catalog"]) for entry in sources
        ) else None
        if location is None or not location.is_absolute():
            raise ConfigError(self.provenance[_SOURCES][0], _SOURCES, "unbound-user-location")
        return location


class _Line:
    """Cursor for the single-line portion of the restricted YAML grammar."""

    def __init__(self, source: Layer, number: int, text: str) -> None:
        self.source = source
        self.number = number
        self.text = text
        self.pos = 0

    def error(self, code: str = "unsupported-yaml") -> ConfigError:
        return ConfigError(self.source, "document", code, line=self.number)

    def peek(self) -> str:
        while self.pos < len(self.text) and self.text[self.pos] == " ":
            self.pos += 1
        return self.text[self.pos : self.pos + 1]

    def end(self) -> bool:
        char = self.peek()
        return not char or (char == "#" and (self.pos == 0 or self.text[self.pos - 1] == " "))

    def token(self, pattern: re.Pattern[str]) -> str:
        self.peek()
        match = pattern.match(self.text, self.pos)
        if match is None:
            raise self.error()
        self.pos = match.end()
        return match[0]

    def key(self) -> str:
        key = self.token(_KEY)
        if self.peek() != ":":
            raise self.error()
        self.pos += 1
        if self.text[self.pos : self.pos + 1] not in ("", " "):
            raise self.error()
        return key

    def value(self, depth: int) -> Node:
        if depth > _MAX_DEPTH:
            raise self.error("too-deep")
        char = self.peek()
        if char == "{":
            self.pos += 1
            mapping: dict[str, Node] = {}
            if self.peek() != "}":
                while True:
                    key = self.key()
                    if key in mapping:
                        raise self.error("duplicate-key")
                    if len(mapping) >= _MAX_ITEMS:
                        raise self.error("too-many-items")
                    mapping[key] = self.value(depth + 1)
                    if self.peek() != ",":
                        break
                    self.pos += 1
            if self.peek() != "}":
                raise self.error()
            self.pos += 1
            return mapping
        if char == "[":
            self.pos += 1
            sequence: list[Node] = []
            if self.peek() != "]":
                while True:
                    if len(sequence) >= _MAX_ITEMS:
                        raise self.error("too-many-items")
                    sequence.append(self.value(depth + 1))
                    if self.peek() != ",":
                        break
                    self.pos += 1
            if self.peek() != "]":
                raise self.error()
            self.pos += 1
            return sequence
        if char == '"':
            try:
                return cast(str, json.loads(self.token(_QUOTED)))
            except ValueError:
                raise self.error() from None
        plain = self.token(_PLAIN)
        if plain in ("true", "false"):
            return plain == "true"
        if plain[0].isdigit():
            return int(plain)
        # Don't reinterpret other common YAML null/boolean/numeric spellings as strings.
        if plain.lower() in ("null", "true", "false"):
            raise self.error()
        return plain


def _parse(text: str, source: Layer) -> dict[str, Node]:
    if len(text) > _MAX_BYTES or len(text.encode("utf-8", errors="surrogatepass")) > _MAX_BYTES:
        raise ConfigError(source, "document", "too-large")
    lines: list[tuple[int, _Line]] = []
    for number, raw in enumerate(text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        content = raw.lstrip(" ")
        line = _Line(source, number, content)
        if any(ord(char) < 32 or char in "\x85\u2028\u2029" for char in raw):
            raise line.error()
        if not line.end():
            lines.append((len(raw) - len(content), line))

    def mapping(index: int, indent: int, depth: int) -> tuple[dict[str, Node], int]:
        result: dict[str, Node] = {}
        while index < len(lines) and lines[index][0] >= indent:
            actual, line = lines[index]
            if actual != indent:
                raise line.error()
            if depth > _MAX_DEPTH:
                raise line.error("too-deep")
            key = line.key()
            if key in result:
                raise line.error("duplicate-key")
            if len(result) >= _MAX_ITEMS:
                raise line.error("too-many-items")
            index += 1
            if line.end():
                if index == len(lines) or lines[index][0] <= indent:
                    raise line.error()
                result[key], index = mapping(index, lines[index][0], depth + 1)
            else:
                result[key] = line.value(depth + 1)
                if not line.end():
                    raise line.error()
        return result, index

    return mapping(0, 0, 0)[0]


def _packaged(filename: str) -> str:
    try:
        with (_CONFIG / filename).open("rb") as stream:
            data = stream.read(_MAX_BYTES + 1)
        if len(data) > _MAX_BYTES:
            raise ConfigError(Layer.DEFAULTS, "document", "too-large")
        return data.decode("utf-8")
    except (OSError, UnicodeError):
        raise ConfigError(Layer.DEFAULTS, "document", "unreadable-package") from None


type _Schema = dict[str, object]


def _validate(node: Node, schema: _Schema, definitions: _Schema, source: Layer, field: str = "") -> None:
    """Validate the closed set of Draft 2020-12 assertions used by our bundled schema."""
    path = field or "document"
    if "$ref" in schema:
        name = cast(str, schema["$ref"]).removeprefix("#/$defs/")
        schema = cast(_Schema, definitions[name])
    expected = schema.get("type")
    if (
        (expected == "integer" and type(node) is not int)
        or (expected == "string" and not isinstance(node, str))
        or (expected == "boolean" and not isinstance(node, bool))
        or (expected == "object" and not isinstance(node, dict))
        or (expected == "array" and not isinstance(node, list))
    ):
        raise ConfigError(source, path, "invalid-value", authority=Layer.DEFAULTS)
    if "const" in schema:
        constant = schema["const"]
        if type(node) is not type(constant) or node != constant:
            raise ConfigError(source, path, "invalid-value", authority=Layer.DEFAULTS)
    if "enum" in schema and node not in cast(list[str], schema["enum"]):
        raise ConfigError(source, path, "invalid-value", authority=Layer.DEFAULTS)
    if "pattern" in schema and (
        not isinstance(node, str) or re.fullmatch(cast(str, schema["pattern"]), node) is None
    ):
        raise ConfigError(source, path, "invalid-value", authority=Layer.DEFAULTS)
    if isinstance(node, dict):
        properties = cast(dict[str, _Schema], schema.get("properties", {}))
        for key in node:
            if key not in properties:
                # Unknown keys can themselves contain sensitive data.
                raise ConfigError(source, path, "unknown-field")
        for key in cast(list[str], schema.get("required", [])):
            if key not in node:
                raise ConfigError(source, f"{field}.{key}" if field else key, "missing-field")
        for key in sorted(node):
            _validate(node[key], properties[key], definitions, source, f"{field}.{key}" if field else key)
    if isinstance(node, list):
        if schema.get("uniqueItems") is True and any(item in node[:index] for index, item in enumerate(node)):
            raise ConfigError(source, path, "duplicate-item")
        items = cast(_Schema, schema["items"])
        for index, item in enumerate(node):
            _validate(item, items, definitions, source, f"{field}[{index}]")


def _freeze(value: Node) -> ConfigValue:
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(val) for key, val in sorted(value.items())})
    return value


def _leaves(mapping: dict[str, Node], prefix: str = "") -> dict[str, ConfigValue]:
    leaves: dict[str, ConfigValue] = {}
    for key, value in sorted(mapping.items()):
        field = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            leaves.update(_leaves(value, field))
        else:
            leaves[field] = _freeze(value)
    return leaves


def _strings(value: ConfigValue) -> tuple[str, ...]:
    return cast(tuple[str, ...], value)


def _under(field: str, prefix: str) -> bool:
    return field == prefix or field.startswith(prefix + ".")


class _Resolution:
    def __init__(self) -> None:
        self.values: dict[str, ConfigValue] = {}
        self.provenance: dict[str, tuple[Layer, ...]] = {}
        self.denials: dict[str, Layer] = {}
        self.locks: dict[str, Layer] = {}
        self.denied_permissions: dict[str, Layer] = {}
        self.origin_constraints: set[Layer] = set()

    def check_lock(self, field: str, value: ConfigValue, source: Layer) -> bool:
        for locked, owner in self.locks.items():
            if _under(field, locked):
                if self.values.get(field) != value:
                    raise ConfigError(source, field, "locked", authority=owner)
                return True
        return False

    def add(self, inputs: dict[str, ConfigValue], source: Layer) -> None:
        for field in (_SOURCES, _LOCKS):
            if field in inputs and source not in (Layer.DEFAULTS, Layer.USER):
                raise ConfigError(source, field, "trusted-layer-required", authority=Layer.USER)
        for origin in _strings(inputs.get(_DENY, ())):
            self.denials.setdefault(origin, source)
            self.origin_constraints.add(source)
        for origin in _strings(inputs.get(_ALLOW, ())):
            if origin in self.denials:
                raise ConfigError(source, _ALLOW, "denied-origin", authority=self.denials[origin])
        if _ALLOW in inputs:
            self.origin_constraints.add(source)

        for field, value in inputs.items():
            if field in (_LOCKS, _SOURCES):
                continue
            if self.check_lock(field, value, source):
                continue
            incoming = (source,)
            previous = self.provenance.get(field, ())
            if field in (_ROLES, _ALLOW) and previous:
                subset = frozenset(_strings(value))
                value = tuple(item for item in _strings(self.values[field]) if item in subset)
            elif field == _DENY:
                value = tuple(self.denials)
            elif field in _PERMISSIONS:
                if value is False:
                    self.denied_permissions.setdefault(field, source)
                value = field not in self.denied_permissions
            elif field == _OBSERVE and self.values.get(field) == "required":
                value = "required"
            if field in (_ROLES, _ALLOW, _DENY, _OBSERVE) or field in _PERMISSIONS:
                incoming = previous + incoming
            self.values[field] = value
            self.provenance[field] = incoming

        # Origin constraints only narrow. Filter at this layer's boundary so an
        # existing lock sees any removal, and new locks capture the narrowed value.
        sources = cast(
            tuple[Mapping[str, str], ...], inputs.get(_SOURCES, self.values.get(_SOURCES, ())),
        )
        if _SOURCES in inputs and len({entry["id"] for entry in sources}) != len(sources):
            raise ConfigError(source, _SOURCES, "duplicate-origin")
        allowed_origins = self.values.get(_ALLOW)
        allowed = None if allowed_origins is None else frozenset(_strings(allowed_origins))
        active = tuple(
            entry for entry in sources
            if entry["id"] not in self.denials and (allowed is None or entry["id"] in allowed)
        )
        if not self.check_lock(_SOURCES, active, source):
            self.values[_SOURCES] = active
            if _SOURCES in inputs:
                self.provenance[_SOURCES] = (source,)

        if _LOCKS in inputs:
            for name in _strings(inputs[_LOCKS]):
                if not any(
                    _under(existing, name) and not _under(existing, "policy") and existing != "version"
                    for existing in self.values
                ):
                    raise ConfigError(source, _LOCKS, "invalid-lock-target")
                self.locks.setdefault(name, source)
            self.values[_LOCKS] = tuple(self.locks)
            self.provenance[_LOCKS] = self.provenance.get(_LOCKS, ()) + (source,)

    def finish(self, selected_mode: ArtifactMode | None) -> EffectiveConfig:
        allowed = self.values.get(_ALLOW)
        if allowed is not None:
            allowed = tuple(origin for origin in _strings(allowed) if origin not in self.denials)
            self.values[_ALLOW] = allowed
            self.provenance[_ALLOW] = _ordered_layers(set(self.provenance[_ALLOW]) | set(self.denials.values()))
        self.provenance[_SOURCES] = _ordered_layers(set(self.provenance[_SOURCES]) | self.origin_constraints)

        mode = ArtifactMode(self.values[_MODE])
        owner = self.provenance[_MODE][0]
        if selected_mode is not None and selected_mode is not mode:
            self.check_lock(_MODE, selected_mode.value, Layer.SELECTION)
            self.values[_MODE] = selected_mode.value
            self.provenance[_MODE] = (Layer.SELECTION,)
            mode, owner = selected_mode, Layer.SELECTION
        if mode is not ArtifactMode.OPENSPEC_MANAGED:
            allowed_field = f"bridge.artifacts.{mode}.allowed"
            if self.values.get(allowed_field) is not True:
                raise ConfigError(owner, _MODE, "mode-denied", authority=self.denied_permissions.get(allowed_field))
            if selected_mode is None:
                raise ConfigError(owner, _MODE, "explicit-selection-required")
        return EffectiveConfig(
            MappingProxyType(dict(sorted(self.values.items()))),
            MappingProxyType(dict(sorted(self.provenance.items()))), mode,
        )


def _ordered_layers(layers: set[Layer]) -> tuple[Layer, ...]:
    return tuple(layer for layer in Layer if layer in layers)


def resolve_config(
    *, user: str | None = None, host_profile: str | None = None,
    project: str | None = None, change: str | None = None,
    selected_mode: str | None = None,
) -> EffectiveConfig:
    """Resolve immutable v1 settings; the caller selects files and owns authorization.

    ``selected_mode`` is an explicit operation input, not inferred from a
    permitted or configured mode. It cannot bypass permissions or locks.
    """
    try:
        mode = None if selected_mode is None else ArtifactMode(selected_mode)
    except ValueError:
        raise ConfigError(Layer.SELECTION, _MODE, "invalid-value") from None
    try:
        schema = cast(_Schema, json.loads(_packaged("bridge.schema.json")))
        definitions = cast(_Schema, schema["$defs"])
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        if isinstance(exc, ConfigError):
            raise
        raise ConfigError(Layer.DEFAULTS, "document", "invalid-schema") from None
    resolution = _Resolution()
    for layer, text in (
        (Layer.DEFAULTS, _packaged("defaults.yaml")), (Layer.USER, user),
        (Layer.HOST_PROFILE, host_profile), (Layer.PROJECT, project), (Layer.CHANGE, change),
    ):
        if text is None:
            continue
        document = _parse(text, layer)
        _validate(document, schema, definitions, layer)
        resolution.add(_leaves(document), layer)
    return resolution.finish(mode)
