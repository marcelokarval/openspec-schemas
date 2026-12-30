"""Offline BR-CODEX controls; the fixtures never invoke Codex or a patch tool."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import redirect_stderr
from dataclasses import replace
from hashlib import sha256
import io
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
from typing import TYPE_CHECKING, cast
import unittest

from bridge.qualification import Composition, qualify

if TYPE_CHECKING:
    from adapters.codex import pre_tool_use as codex


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "adapters" / "codex" / "pre_tool_use.py"
PRIVATE = "PRIVATE-FIXTURE"
PATCH = (
    "*** Begin Patch\n"
    "*** Add File: add.txt\n"
    "+PRIVATE-FIXTURE\n"
    "+*** Delete File: not-an-endpoint.txt\n"
    "*** Update File: old.txt\n"
    "*** Move to: moved.txt\n"
    "@@\n"
    "-old\n"
    "+new\n"
    "*** End of File\n"
    "*** Delete File: delete.txt\n"
    "*** End Patch\n"
)
DENY_DETAIL = {"hookEventName": "PreToolUse", "permissionDecision": "deny",
               "permissionDecisionReason": "Bridge: operation refused or unqualified"}


def encode(data: object) -> bytes:
    return json.dumps(data).encode("utf-8")


def _decision(event: dict[str, object], *, blocked: bool = False) -> dict[str, object]:
    return {
        "version": 1, "kind": "gate-result",
        "composition": event["composition"], "binding": event["binding"],
        "decision": "refuse" if blocked else "abstain",
        "reason": "policy-blocked" if blocked else "no-objection",
    }


class GateFixture:
    def __init__(self, respond: Callable[[dict[str, object]], bytes] | None = None) -> None:
        self.requests: list[dict[str, object]] = []
        self.respond = respond

    def __call__(self, data: bytes) -> bytes:
        event = cast(dict[str, object], json.loads(data))
        self.requests.append(event)
        if self.respond is not None:
            return self.respond(event)
        return encode(_decision(event))


class CodexAdapterTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.workdir = self.root / "work"
        self.workdir.mkdir()
        (self.workdir / "old.txt").write_text("old\n", encoding="utf-8")
        (self.workdir / "delete.txt").write_text("delete\n", encoding="utf-8")
        self.composition = Composition(
            harness="codex", version="0.180.0", backend_sha256="a" * 64,
            binary_sha256="b" * 64, plugin_sha256s=(), adapter_revision="c" * 64,
            operation="apply_patch", capability="local-pre-tool-use", policy_sha256="d" * 64,
            root="root-1", target="local-1",
        )

    def adapter(self):
        if not HOOK.is_file():
            self.fail("No portable Codex PreToolUse decision for this fixture")
        from adapters.codex import pre_tool_use
        return pre_tool_use

    def policy(self, *names: str) -> codex.BindingPolicy:
        return self.adapter().BindingPolicy(
            composition=self.composition, native_session="native-session", session="opaque-session",
            assignment="assignment-1", change="portable-bridge", scope="write-scope", snapshot="snapshot-1",
            workspace=self.root, workdirs=frozenset({self.workdir}),
            writable_paths=frozenset(self.workdir / name for name in names),
        )

    def complete_policy(self) -> codex.BindingPolicy:
        return self.policy("add.txt", "old.txt", "moved.txt", "delete.txt")

    def event(self, **overrides: object) -> dict[str, object]:
        return {
            "hook_event_name": "PreToolUse", "tool_name": "apply_patch",
            "session_id": "native-session", "turn_id": "turn-1", "tool_use_id": "call-1",
            "cwd": str(self.workdir), "workspace_cwd": str(self.root),
            "tool_target_is_remote": False, "tool_input": {"command": PATCH},
            "model": "fixture-model", "permission_mode": "default", "transcript_path": PRIVATE,
            **overrides,
        }

    def check(
        self, event: dict[str, object] | bytes, policy: codex.BindingPolicy | None,
        gate: codex.Gate | None,
    ) -> bool:
        return self.adapter().admit(
            event if isinstance(event, bytes) else encode(event),
            launch_cwd=self.root, policy=policy, gate=gate,
        )

    def test_ac_codex_patch_refuses_if_any_endpoint_is_outside_assignment(self) -> None:
        names = ("add.txt", "old.txt", "moved.txt", "delete.txt")
        for excluded in names:
            with self.subTest(excluded=excluded):
                gate = GateFixture()
                self.assertFalse(self.check(self.event(), self.policy(*(n for n in names if n != excluded)), gate))
                self.assertEqual(gate.requests, [])
                self.assertFalse((self.workdir / "add.txt").exists())
                self.assertFalse((self.workdir / "moved.txt").exists())
                self.assertEqual((self.workdir / "old.txt").read_text(encoding="utf-8"), "old\n")
                self.assertEqual((self.workdir / "delete.txt").read_text(encoding="utf-8"), "delete\n")

    def test_ac_codex_patch_missing_or_refusing_gate_stops_the_whole_request(self) -> None:
        def unavailable(_event: dict[str, object]) -> bytes:
            raise OSError(PRIVATE)

        for gate in (
            None, GateFixture(unavailable), GateFixture(lambda event: encode(_decision(event, blocked=True))),
        ):
            with self.subTest(gate=gate):
                self.assertFalse(self.check(self.event(), self.complete_policy(), gate))
                self.assertFalse((self.workdir / "moved.txt").exists())
        self.assertFalse(self.check(self.event(), None, GateFixture()))

    def test_ac_codex_patch_positive_sends_only_the_bound_checked_event(self) -> None:
        gate = GateFixture()
        self.assertTrue(self.check(self.event(), self.complete_policy(), gate))
        event, = gate.requests
        self.assertEqual(set(event), {"version", "kind", "phase", "composition", "binding"})
        self.assertEqual((event["version"], event["kind"], event["phase"]), (1, "native-event", "checked"))
        self.assertEqual(event["composition"], {
            "harness": "codex", "version": "0.180.0", "backend_sha256": "a" * 64,
            "binary_sha256": "b" * 64, "plugin_sha256s": [], "adapter_revision": "c" * 64,
            "operation": "apply_patch", "capability": "local-pre-tool-use", "policy_sha256": "d" * 64,
            "root": "root-1", "target": "local-1",
        })
        binding = cast(dict[str, str], event["binding"])
        self.assertEqual(set(binding), {"session", "root", "target", "call", "request_sha256"})
        self.assertEqual((binding["session"], binding["root"], binding["target"]),
                         ("opaque-session", "root-1", "local-1"))
        self.assertRegex(binding["call"], r"^[a-f0-9]{64}$")
        self.assertRegex(binding["request_sha256"], r"^[a-f0-9]{64}$")
        for private in (PRIVATE, str(self.root), "native-session", "call-1", "add.txt", "fixture-model"):
            self.assertNotIn(private, json.dumps(event))
        policy = self.complete_policy()
        self.assertTrue(self.check(self.event(), replace(policy, snapshot="snapshot-2"), gate))
        self.assertTrue(self.check(self.event(tool_input={"command": PATCH.replace("+new", "+other")}), policy, gate))
        self.assertTrue(self.check(self.event(tool_use_id="call-2"), policy, gate))
        second, third, fourth = (cast(dict[str, str], item["binding"]) for item in gate.requests[1:])
        self.assertNotEqual(second["request_sha256"], binding["request_sha256"])
        self.assertNotEqual(third["request_sha256"], binding["request_sha256"])
        self.assertNotEqual(fourth["call"], binding["call"])

    def test_abstention_uses_empty_native_output_not_a_permission_grant(self) -> None:
        hook = self.adapter()
        stdout = io.StringIO()
        status = hook.run_hook(
            io.BytesIO(encode(self.event())), stdout,
            launch_cwd=self.root, policy=self.complete_policy(), gate=GateFixture(),
        )
        # Native refusal remains authoritative: there is no permission update,
        # replacement input, or executor entry from this adapter.
        self.assertEqual((status, stdout.getvalue()), (0, ""))
        self.assertFalse((self.workdir / "moved.txt").exists())

    def assert_mixed_patch_native_denial(self, policy: codex.BindingPolicy, gate: codex.Gate) -> None:
        hook = self.adapter()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stderr(stderr):
            status = hook.run_hook(
                io.BytesIO(encode(self.event())), stdout,
                launch_cwd=self.root, policy=policy, gate=gate,
            )

        output = stdout.getvalue()
        self.assertEqual((status, stderr.getvalue()), (0, ""))
        self.assertNotIn(PRIVATE, output)
        self.assertEqual(json.loads(output), {"hookSpecificOutput": DENY_DETAIL})
        self.assertEqual({path.relative_to(self.root) for path in self.root.rglob("*")},
                         {Path("work"), Path("work/old.txt"), Path("work/delete.txt")})
        self.assertEqual((self.workdir / "old.txt").read_bytes(), b"old\n")
        self.assertEqual((self.workdir / "delete.txt").read_bytes(), b"delete\n")

    def test_ac_codex_patch_native_denial_for_excluded_move_destination(self) -> None:
        gate = GateFixture()
        self.assert_mixed_patch_native_denial(self.policy("add.txt", "old.txt", "delete.txt"), gate)
        self.assertEqual(gate.requests, [])

    def test_ac_codex_patch_native_denial_when_gate_unavailable(self) -> None:
        def unavailable(_event: dict[str, object]) -> bytes:
            raise OSError(PRIVATE)

        gate = GateFixture(unavailable)
        self.assert_mixed_patch_native_denial(self.complete_policy(), gate)
        self.assertEqual(len(gate.requests), 1)

    def test_gate_reply_is_exactly_correlated_and_cannot_grant_permission(self) -> None:
        def unrelated(event: dict[str, object]) -> bytes:
            binding = {**cast(dict[str, str], event["binding"]), "request_sha256": sha256(b"other").hexdigest()}
            return encode({**_decision(event), "binding": binding})

        responses: tuple[Callable[[dict[str, object]], bytes], ...] = (
            unrelated,
            lambda event: encode({**_decision(event), "version": True}),
            lambda event: encode({**_decision(event), "decision": "allow"}),
            lambda event: encode({**_decision(event), "reason": "policy-blocked"}),
            lambda event: encode({**_decision(event), "private": PRIVATE}),
            lambda event: b'{"version":1,' + encode(_decision(event))[1:],
            lambda _event: b"\xff",
        )
        for reply in responses:
            with self.subTest(reply=reply):
                self.assertFalse(self.check(self.event(), self.complete_policy(), GateFixture(reply)))

    def test_workdir_cannot_substitute_for_the_workspace_or_rebase_scope(self) -> None:
        policy, gate = self.complete_policy(), GateFixture()
        for event in (
            self.event(workspace_cwd=str(self.workdir)), self.event(cwd=str(self.root)),
            self.event(cwd="work"), self.event(tool_input={"command": PATCH, "workdir": str(self.root)}),
            self.event(cwd=f"{self.root}/./work"),
        ):
            with self.subTest(event=event):
                self.assertFalse(self.check(event, policy, gate))
        self.assertFalse(self.adapter().admit(
            encode(self.event()), launch_cwd=self.workdir, policy=policy, gate=gate,
        ))
        other = self.root / "other"
        other.mkdir()
        self.assertFalse(self.check(self.event(cwd=str(other)), replace(policy, workdirs=frozenset({other})), gate))
        self.assertEqual(gate.requests, [])

    def test_paths_use_effective_cwd_and_cannot_follow_filesystem_aliases(self) -> None:
        policy, gate = self.complete_policy(), GateFixture()
        absolute = self.event(tool_input={"command": PATCH.replace("add.txt", str(self.workdir / "add.txt"))})
        self.assertTrue(self.check(absolute, policy, gate))
        for target in ("../outside", "sub/./add.txt", "sub//add.txt", "add.txt/", "file:///add.txt"):
            with self.subTest(target=target):
                event = self.event(tool_input={"command": PATCH.replace("add.txt", target)})
                self.assertFalse(self.check(event, policy, gate))
        alias = self.workdir / "add.txt"
        protected = self.workdir / "old.txt"
        alias.symlink_to(protected)
        self.assertFalse(self.check(self.event(), policy, gate))
        alias.unlink()
        alias.hardlink_to(protected)
        self.assertFalse(self.check(self.event(), policy, gate))
        self.assertEqual(len(gate.requests), 1)

    def test_ambiguous_mixed_patch_is_not_partially_submitted(self) -> None:
        malformed = (
            PATCH.replace("*** Move to: moved.txt", " *** Move to: moved.txt"),
            PATCH.replace("*** Move to: moved.txt", "*** Move to: moved.txt\n*** Move to: other.txt"),
            PATCH.replace("*** Delete File", "*** Mystery", 2),
            PATCH.replace("*** End Patch", "*** End Patch\n*** Delete File: other.txt\n*** End Patch"),
            PATCH.replace("*** Begin Patch", "*** Begin Patch\n*** Environment ID: remote"),
            PATCH.replace("@@\n", ""),
            "apply_patch <<'PATCH'\n" + PATCH + "PATCH\n",
        )
        gate = GateFixture()
        for patch in malformed:
            with self.subTest(patch=patch):
                self.assertFalse(self.check(self.event(tool_input={"command": patch}), self.complete_policy(), gate))
        self.assertEqual(gate.requests, [])
        self.assertTrue(self.check(
            self.event(tool_input={"command": PATCH.replace("\n", "\r\n")}), self.complete_policy(), gate,
        ))

    def test_ac_codex_gap_does_not_borrow_events_or_trust_from_other_routes(self) -> None:
        policy, gate = self.complete_policy(), GateFixture()
        for event in (
            self.event(tool_name="write_stdin"), self.event(tool_name="Bash"),
            self.event(tool_name="mcp__fixture__apply_patch"), self.event(hook_event_name="PostToolUse"),
            self.event(session_id="other-session"), self.event(tool_use_id=None),
            self.event(tool_target_is_remote=True), self.event(tool_target_is_remote=0),
            self.event(parent_tool_use_id="shell-call"),
            {key: value for key, value in self.event().items() if key != "tool_target_is_remote"},
        ):
            with self.subTest(event=event):
                self.assertFalse(self.check(event, policy, gate))
        self.assertEqual(gate.requests, [])
        self.assertIsNone(qualify(self.composition, contract_level=1).live_level)

    def test_invalid_input_returns_a_fixed_veto_without_echo_or_dispatch(self) -> None:
        hook = self.adapter()
        gate = GateFixture()
        for raw in (
            b'{"cwd":"PRIVATE-FIXTURE",' + encode(self.event())[1:],
            encode(self.event()).replace(b'"transcript_path": "PRIVATE-FIXTURE"', b'"transcript_path": NaN'),
            b" " * (4 * 1024 * 1024) + encode(self.event()),
        ):
            with self.subTest(size=len(raw)):
                stdout = io.StringIO()
                status = hook.run_hook(
                    io.BytesIO(raw), stdout, launch_cwd=self.root, policy=self.complete_policy(), gate=gate,
                )
                self.assertEqual(status, 0)
                self.assertEqual(json.loads(stdout.getvalue()), {"hookSpecificOutput": DENY_DETAIL})
        self.assertEqual(gate.requests, [])

    def test_example_is_scoped_and_the_unbound_command_entry_refuses(self) -> None:
        config = HOOK.with_name("hooks.example.json")
        self.assertTrue(config.is_file(), "Missing inactive Codex registration example")
        data = cast(dict[str, dict[str, list[dict[str, object]]]], json.loads(config.read_text(encoding="utf-8")))
        self.assertEqual(set(data["hooks"]), {"PreToolUse"})
        group, = data["hooks"]["PreToolUse"]
        self.assertEqual(group["matcher"], "^apply_patch$")
        handler, = cast(list[dict[str, object]], group["hooks"])
        self.assertEqual((handler["type"], handler["onFailure"]), ("command", "block"))
        self.assertIs(handler["async"], False)
        argv = shlex.split(cast(str, handler["command"]))
        self.assertEqual(argv, ["/usr/bin/python3", "-IB", "/ABSOLUTE/TRUSTED/CODEX_BRIDGE_WRAPPER.py"])
        self.assertFalse(Path(argv[-1]).exists(), "The example must not activate a wrapper")
        result = subprocess.run(
            [*argv[:-1], str(HOOK)], input=encode(self.event()), capture_output=True, timeout=5, check=False,
        )
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(json.loads(result.stdout), {"hookSpecificOutput": DENY_DETAIL})
