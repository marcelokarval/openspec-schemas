from __future__ import annotations

import json
import unittest
from dataclasses import replace

from bridge.inventory import SourceEntry, compare_inventories


def source(path: str) -> SourceEntry:
    return SourceEntry(
        path=path,
        revision="published/ref",
        content_id="1" * 64,
        mode="100644",
        owner="bridge-maintainer",
        consumer="portable-bridge",
        classification="redistributable",
        fresh=True,
    )


class InventoryTest(unittest.TestCase):
    def test_ac_inventory_diff_accounts_for_observer_and_launcher(self) -> None:
        result = compare_inventories(
            [source("schema.yaml"), source("guide.md"), source("bin/launcher")],
            [
                replace(source("guide.md"), revision="installed/2.2"),
                source("schema.yaml"),
                replace(source("bin/launcher"), content_id="2" * 64),
                replace(source("observer.py"), consumer="observer-service"),
            ],
        )

        self.assertEqual(
            result["totals"],
            {"equal": 2, "diverged": 1, "local-only": 1, "missing": 0,
             "private": 0, "unreadable": 0, "ambiguous": 0},
        )
        self.assertEqual(
            [(row["path"], row["disposition"]) for row in result["paths"]],
            [("bin/launcher", "diverged"), ("guide.md", "equal"),
             ("observer.py", "local-only"), ("schema.yaml", "equal")],
        )
        launcher = result["paths"][0]
        self.assertEqual(launcher["promotion"], "review-required")
        self.assertEqual(
            launcher["observed"],
            {"revision": "published/ref", "content_id": "2" * 64, "mode": "100644",
             "owner": "bridge-maintainer", "consumer": "portable-bridge",
             "classification": "redistributable", "availability": "present"},
        )
        observer = result["paths"][2]
        self.assertIsNone(observer["reference"])
        self.assertEqual(
            observer["observed"],
            {"revision": "published/ref", "content_id": "1" * 64, "mode": "100644",
             "owner": "bridge-maintainer", "consumer": "observer-service",
             "classification": "redistributable", "availability": "present"},
        )
        self.assertTrue(result["comparison_complete"])

    def test_ac_inventory_hold_blocks_and_redacts_unresolved_paths(self) -> None:
        result = compare_inventories(
            [source("observer"), source("ownerless"), source("unreadable")],
            [
                replace(
                    source("observer"), classification="possible-private", content_id="f" * 64,
                    consumer="private-consumer-name", revision="/home/example/private",
                ),
                replace(source("ownerless"), owner=None),
                replace(source("unreadable"), availability="unreadable", content_id=None),
            ],
        )

        self.assertEqual(
            [(row["path"], row["disposition"], row["reasons"]) for row in result["paths"]],
            [("observer", "private", ["possible-private"]),
             ("ownerless", "ambiguous", ["unknown-owner"]),
             ("unreadable", "unreadable", ["unreadable"])],
        )
        self.assertEqual(
            result["totals"],
            {"equal": 0, "diverged": 0, "local-only": 0, "missing": 0,
             "private": 1, "unreadable": 1, "ambiguous": 1},
        )
        for row in result["paths"]:
            self.assertEqual(row["promotion"], "blocked")
            self.assertIsNone(row["reference"])
            self.assertIsNone(row["observed"])
        self.assertFalse(result["comparison_complete"])
        rendered = json.dumps(result)
        for private in ("private-consumer-name", "/home/example/private", "f" * 64):
            self.assertNotIn(private, rendered)

    def test_mode_change_diverges_even_when_content_matches(self) -> None:
        result = compare_inventories(
            [replace(source("bin/launcher"), mode="100755")], [source("bin/launcher")],
        )
        self.assertEqual(result["paths"][0]["disposition"], "diverged")

    def test_missing_observation_blocks_without_losing_reference(self) -> None:
        result = compare_inventories(
            [source("implicit"), source("known")],
            [SourceEntry(path="explicit", availability="missing"),
             SourceEntry(path="known", availability="missing")],
        )
        self.assertEqual(
            [(row["path"], row["disposition"], row["promotion"]) for row in result["paths"]],
            [("explicit", "missing", "blocked"), ("implicit", "missing", "blocked"),
             ("known", "missing", "blocked")],
        )
        self.assertIsNotNone(result["paths"][1]["reference"])
        self.assertIsNone(result["paths"][1]["observed"])
        self.assertFalse(result["comparison_complete"])

    def test_stale_and_unclassified_metadata_never_compare_equal(self) -> None:
        result = compare_inventories(
            [source("old"), source("unclassified")],
            [replace(source("old"), fresh=False),
             replace(source("unclassified"), classification="unclassified")],
        )
        self.assertEqual(
            [(row["disposition"], row["reasons"]) for row in result["paths"]],
            [("ambiguous", ["stale-evidence"]), ("ambiguous", ["unclassified"])],
        )
        self.assertFalse(result["comparison_complete"])

    def test_stale_reference_absence_cannot_establish_local_only(self) -> None:
        absent = SourceEntry(path="adapter.py", availability="missing", fresh=False)
        observed = [source("adapter.py")]
        confirmed = compare_inventories([replace(absent, fresh=True)], observed)
        self.assertEqual(confirmed["paths"][0]["disposition"], "local-only")
        self.assertEqual(confirmed["paths"][0]["promotion"], "review-required")
        self.assertTrue(confirmed["comparison_complete"])

        stale = compare_inventories([absent], observed)
        row = stale["paths"][0]
        self.assertEqual(row["disposition"], "ambiguous")
        self.assertEqual(row["reasons"], ["stale-evidence"])
        self.assertEqual(row["promotion"], "blocked")
        self.assertIsNone(row["observed"])
        self.assertFalse(stale["comparison_complete"])

    def test_incomplete_or_incomparable_present_metadata_is_ambiguous(self) -> None:
        reference = source("adapter.py")
        for label, observed in (
            ("content_id", replace(reference, content_id="unsupported-fingerprint")),
            ("mode", replace(reference, mode="non-comparable-mode")),
            ("revision", replace(reference, revision=None)),
            ("consumer", replace(reference, consumer=None)),
        ):
            with self.subTest(field=label):
                result = compare_inventories([reference], [observed])
                self.assertEqual(result["paths"][0]["disposition"], "ambiguous")
                self.assertEqual(result["paths"][0]["reasons"], ["invalid-metadata"])

    def test_duplicate_path_cannot_silently_select_a_source(self) -> None:
        result = compare_inventories(
            [source("adapter.py"), replace(source("adapter.py"), content_id="2" * 64)],
            [source("adapter.py")],
        )
        self.assertEqual(len(result["paths"]), 1)
        self.assertEqual(result["paths"][0]["disposition"], "ambiguous")
        self.assertEqual(result["paths"][0]["reasons"], ["duplicate-path"])
        self.assertFalse(result["comparison_complete"])

    def test_unsafe_path_labels_are_accounted_for_but_not_echoed(self) -> None:
        labels = [
            "/home/example/session", "../secrets/file", "C:\\user\\operator",
            "user@workstation", "ssh://user@workstation/secret",
        ]
        result = compare_inventories([], (source(path) for path in labels))
        self.assertEqual(result["totals"]["ambiguous"], 5)
        self.assertEqual(len(result["paths"]), 5)
        for row in result["paths"]:
            self.assertIsNone(row["path"])
            self.assertEqual(row["promotion"], "blocked")
            self.assertEqual(row["reasons"], ["invalid-path"])
        rendered = json.dumps(result)
        for path in labels:
            self.assertNotIn(json.dumps(path), rendered)

    def test_systemd_template_name_is_a_public_logical_path(self) -> None:
        path = "engineering-stack/systemd/karval-engineering-verify@.service"
        result = compare_inventories([source(path)], [source(path)])
        self.assertEqual(result["totals"]["equal"], 1)
        self.assertEqual(result["paths"][0]["path"], path)

    def test_no_evidence_is_not_a_complete_comparison(self) -> None:
        result = compare_inventories([], [])
        self.assertEqual(result["paths"], [])
        self.assertFalse(result["comparison_complete"])
