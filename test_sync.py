import io
import json
import unittest
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from county import DATA, adjustments, areas
from generate import AREAS, CHANGES, build
from sync_ritmic import sync, validate


class SyncTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.target = Path(directory.name) / "ritmic.json"
        self.original = json.dumps(DATA, ensure_ascii=False, indent=2) + "\n"
        self.target.write_text(self.original, encoding="utf-8")

    @patch("builtins.print")
    def test_import_changes_and_keep_other_operators(self, _):
        data = deepcopy(DATA)
        row = next(r for r in data["lot"] if "Corocăiești" in r[1])
        row[2:5] = [3, 2, "odd"]
        data["glass"]["Verești"][0] = "Vineri · Săptămâni pare"
        data["streets"] = {day: [s for s in names if s != "Depoului"]
                           for day, names in data["streets"].items()}
        data["streets"].setdefault("Joi", []).append("Depoului")
        data["changes"] = [
            dict(route="corocaiesti", bins=["black"], kind="move", date="2026-12-16", to="2026-12-17"),
            dict(route="corocaiesti", bins=["black"], kind="cancel", date="2026-12-23"),
            dict(route="corocaiesti", bins=["black"], kind="extra", date="2026-12-24"),
        ]
        with patch("sync_ritmic.urlopen", side_effect=lambda *a, **k: io.BytesIO(json.dumps(data).encode())):
            self.assertTrue(sync(self.target))
            self.assertFalse(sync(self.target))
        saved = json.loads(self.target.read_text(encoding="utf-8"))
        updated = areas(saved)
        for key, route in AREAS.items():
            if route["operator"] != "Ritmic":
                self.assertEqual(route, updated[key])
        now = datetime.fromisoformat("2026-12-16T00:00:00+02:00")
        with patch.dict(AREAS, updated), patch.dict(CHANGES, adjustments(saved), clear=True):
            pickups = build("corocaiesti", now)["pickups"]
            self.assertEqual([(p["date"], p["change"]) for p in pickups if p["bins"] == ["black"]][:3],
                             [("2026-12-17", "move"), ("2026-12-24", "extra"), ("2026-12-30", None)])
            self.assertEqual(next(p["date"] for p in pickups if p["scope"] == "point"), "2026-12-25")
            self.assertEqual(build("suceava-depoului", now)["pickups"][0]["date"], "2026-12-17")

    @patch("builtins.print")
    def test_fallback_keeps_last_snapshot(self, _):
        bad = deepcopy(DATA)
        bad["lot"].pop()
        for failure in (TimeoutError(), io.BytesIO(b"{"), io.BytesIO(json.dumps(bad).encode())):
            with patch("sync_ritmic.urlopen", side_effect=[failure]):
                self.assertFalse(sync(self.target))
            self.assertEqual(self.target.read_text(encoding="utf-8"), self.original)

    def test_reject_foreign_route_and_unexpected_fields(self):
        for route, fields in [("bilca", {}), ("veresti", {"note": "PRIVATE"})]:
            change = dict(route=route, bins=["black"], kind="extra", date="2026-12-18", **fields)
            with self.assertRaises(ValueError):
                validate(dict(DATA, changes=[change]))
