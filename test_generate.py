import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from icalendar import Calendar
from generate import AREAS, build, build_feeds, calendar, dates, pattern, write_feeds
from county import CHANGES, GLASS, LOT, STREETS, WEEK, VERESTI_URL
from operators import coverage

NOW = datetime.fromisoformat("2026-12-15T22:15:00+00:00")


class Tests(unittest.TestCase):
    def test_diasil_gura_humorului_holidays_in_json_and_ics(self):
        now = datetime.fromisoformat("2026-12-20T12:00:00+02:00")
        cases = {
            "gura-humorului-parcului": [
                ("2026-12-21", "black", "move"), ("2026-12-21", "blue-yellow", None),
                ("2026-12-28", "black", "move"), ("2026-12-28", "blue-yellow", None),
                ("2027-01-04", "blue-yellow", None), ("2027-01-08", "black", None),
            ],
            "gura-humorului-sulina": [
                ("2026-12-22", "blue-yellow", "move"), ("2026-12-24", "black", None),
                ("2026-12-29", "blue-yellow", "move"), ("2026-12-31", "black", None),
                ("2027-01-07", "black", None), ("2027-01-08", "blue-yellow", None),
            ],
            "falticeni-2-graniceri": [
                (day, fraction, None)
                for day in ("2026-12-25", "2027-01-01", "2027-01-08")
                for fraction in ("black", "blue-yellow")
            ],
        }
        with TemporaryDirectory() as directory:
            target = Path(directory) / "v1"
            write_feeds(build_feeds(now), now, target)
            for slug, expected in cases.items():
                with self.subTest(slug=slug):
                    feed = json.loads((target / f"{slug}.json").read_text(encoding="utf-8"))
                    self.assertCountEqual(
                        [(p["date"], "-".join(p["bins"]), p["change"])
                         for p in feed["pickups"] if p["date"] <= "2027-01-08"], expected
                    )
                    events = Calendar.from_ical((target / f"{slug}.ics").read_bytes()).walk("VEVENT")
                    self.assertCountEqual(
                        [(str(e["dtstart"].dt), str(e["uid"]), str(e.get("description", "")))
                         for e in events if str(e["dtstart"].dt) <= "2027-01-08"],
                        [(day, f"{slug}-door-{day}-{fraction}@paulramm88.github.io",
                          "Ridicare mutată" if change else "") for day, fraction, change in expected]
                    )

    def test_all_routes_offline(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), patch(
                "socket.socket.connect", side_effect=AssertionError("network")):
            feeds = build_feeds(NOW)
        self.assertEqual(len(feeds), 585)
        self.assertTrue(all(f["generated_at"] == NOW.isoformat() for f in feeds.values()))
        self.assertTrue(all(f["through"] == "2027-04-14" for f in feeds.values()))

    def test_county(self):
        self.assertEqual(len({r[0] for r in LOT}), 29)
        directory = coverage(AREAS)
        self.assertEqual(len({r["id"] for r in directory}), 114)
        self.assertEqual(len(AREAS), 585)
        self.assertEqual({r["operator"] for r in directory},
                         {"Ritmic", "Fritehnic", "Rotmac-Eco", "Diasil Service", "Mitrofan"})
        self.assertTrue(all(bool(r["routes"]) == (r["status"] == "published") for r in directory))
        self.assertIn("FRUMOSU-1.pdf", next(r["source"] for r in directory if r["id"] == "frumosu"))
        self.assertEqual(sum(r["status"] == "published" for r in directory), 83)
        self.assertEqual({slug for r in directory for slug in r["routes"]}, set(AREAS))
        self.assertEqual(sum(a["operator"] == "Ritmic" for a in AREAS.values()), 143)
        self.assertIn("bilca", AREAS)
        self.assertEqual(sum(a["uat"] == "Siret" for a in AREAS.values()), 14)
        for key, area in AREAS.items():
            feed = build(key, NOW)
            actual = set(feed["labels"])
            if area["uat"] == "Suceava":
                self.assertEqual(actual, {"wet"})
            elif area["operator"] == "Ritmic":
                self.assertEqual(actual - {"green"}, {"black", "blue", "yellow"})
                self.assertEqual("green" in actual, area["uat"] in GLASS)
            self.assertTrue(all(p["scope"] == ("point" if p["bins"] == ["green"] and key != "bilca" else "door")
                                for p in feed["pickups"]))

    def test_household_glass_and_updated_schedules(self):
        bilca = build("bilca", NOW)
        self.assertIsNone(bilca["point_source"])
        self.assertEqual([p["date"] for p in bilca["pickups"] if "green" in p["bins"]],
                         ["2027-01-06", "2027-02-03", "2027-03-03", "2027-04-07"])
        self.assertIn("la poartă", calendar(bilca, "bilca", "door").decode())
        def dates_for(slug, key):
            return [p["date"] for p in build(slug, NOW)["pickups"] if key in p["bins"]]
        self.assertEqual(dates_for("calafindesti", "blue")[:3], ["2026-12-16", "2026-12-30", "2027-01-13"])
        self.assertEqual(dates_for("granicesti", "blue")[:2], ["2026-12-17", "2026-12-31"])
        self.assertEqual(dates_for("granicesti", "green")[:2], ["2026-12-24", "2027-01-07"])
        self.assertEqual(dates_for("gramesti", "green")[:2], ["2026-12-28", "2027-01-11"])
        self.assertEqual(dates_for("gramesti", "black")[0], "2026-12-17")
        self.assertEqual(dates_for("moldovita", "black")[0], "2026-12-21")
        self.assertEqual(dates_for("moldovita", "yellow"), [])
        self.assertEqual(dates_for("panaci", "black")[0], "2026-12-19")
        self.assertEqual(dates_for("fundu-moldovei", "blue"), ["2026-12-24"])
        feed = build("fundu-moldovei", NOW)
        self.assertTrue(all(p["projected"] == (p["date"] > "2026-12-31") for p in feed["pickups"]))
        events = Calendar.from_ical(calendar(feed, "fundu-moldovei", "door")).walk("VEVENT")
        self.assertTrue(all(("estimare" in e["summary"]) == (e["dtstart"].dt.year == 2027)
                            for e in events))

    def test_new_operators(self):
        def pickups(slug, key):
            return [p["date"] for p in build(slug, NOW)["pickups"] if key in p["bins"]]
        self.assertEqual(pickups("vicovu-de-sus-laura", "black")[0], "2026-12-16")
        self.assertEqual(pickups("milisauti", "blue")[0], "2026-12-16")
        self.assertEqual(pickups("straja", "black")[0], "2026-12-16")
        self.assertEqual(pickups("siret-28-noiembrie", "black")[0], "2026-12-16")
        self.assertEqual(pickups("siret-sucevei", "green")[0], "2026-12-18")
        self.assertEqual(pickups("brosteni-r1-bistritei-neagra", "black")[0], "2026-12-21")
        self.assertEqual(pickups("brosteni-r3-cotargasi", "black")[0], "2026-12-18")
        self.assertEqual(pickups("brosteni-r3-cotargasi", "yellow"), [])
        self.assertEqual(pickups("brosteni-r3-cotargasi", "blue")[0], "2026-12-22")
        self.assertEqual(pickups("vicovu-de-sus-est", "blue")[0], "2026-12-17")
        self.assertEqual(pickups("falticeni-sucevei", "black")[0], "2026-12-21")
        self.assertEqual(pickups("gura-humorului-sulina", "blue")[0], "2026-12-18")
        self.assertEqual(pickups("gura-humorului-digului-vineri", "blue"), [])
        self.assertEqual(pickups("vatra-dornei-chilia", "yellow")[0], "2026-12-18")
        self.assertEqual(pickups("campulung-moldovenesc-deia", "green")[0], "2026-12-18")
        self.assertEqual(pickups("pojorata", "blue")[:2], ["2026-12-29", "2027-01-12"])
        self.assertEqual(pickups("dorna-candrenilor", "blue"), ["2026-12-18"])
        self.assertEqual(pickups("dorna-candrenilor", "yellow"), [])
        self.assertNotIn("2026-12-25", pickups("radauti-zona-5", "black"))
        self.assertEqual(pickups("putna", "blue")[:2], ["2026-12-19", "2027-01-02"])
        self.assertEqual(pickups("brodina", "blue")[:2], ["2026-12-26", "2027-01-09"])

    @patch.dict(CHANGES, clear=True)
    def test_distinct_routes(self):
        # Check each route against the current timetable, including ISO year rollover.
        start = NOW.date() + timedelta(days=1)
        days = [start + timedelta(days=i) for i in range(120)]
        by_name = {(a["uat"], a["name"]): slug for slug, a in AREAS.items()
                   if a["operator"] == "Ritmic"}
        for uat, names, residual, recycling, parity in LOT:
            for name in names or [uat]:
                feed = build(by_name[uat, name], NOW)
                self.assertEqual([p["date"] for p in feed["pickups"] if "black" in p["bins"]],
                                 [str(d) for d in days if d.isoweekday() == residual])
                expected = [str(d) for d in days if d.isoweekday() == recycling
                            and (parity == "all" or d.isocalendar().week % 2 == (parity == "odd"))]
                self.assertEqual([p["date"] for p in feed["pickups"] if p["bins"] == ["blue", "yellow"]],
                                 expected)
        for day, streets in STREETS.items():
            for street in streets:
                feed = build(by_name["Suceava", "Suceava · " + street], NOW)
                self.assertEqual([p["date"] for p in feed["pickups"]],
                                 [str(d) for d in days if WEEK[d.weekday()] == day])

    @patch.dict(CHANGES, clear=True)
    def test_veresti_villages(self):
        villages = {k for k, v in AREAS.items() if v["uat"] == "Verești"}
        self.assertEqual(villages, {"bursuceni", "corocaiesti", "veresti", "hancea"})
        weekdays, parity = pattern(GLASS["Verești"][0])
        start = NOW.date() + timedelta(days=1)
        days = [start + timedelta(days=i) for i in range(120)]
        expected = [str(d) for d in days if d.weekday() in weekdays
                    and (parity is None or d.isocalendar().week % 2 == parity)]
        for slug in villages:
            feed = build(slug, NOW)
            self.assertEqual(feed["source"], VERESTI_URL)
            self.assertEqual(feed["point_source"], GLASS["Verești"][1])
            self.assertEqual([p["date"] for p in feed["pickups"] if p["scope"] == "point"], expected)

    @patch.dict(CHANGES, clear=True)
    def test_iso_week_and_adjustments(self):
        self.assertEqual([d.isoformat() for d in dates("Marți · Săptămâni impare", NOW.date())][:3],
                         ["2026-12-15", "2026-12-29", "2027-01-05"])
        changes = [dict(kind="move", date="2026-12-09", to="2026-12-17"),
                   dict(kind="cancel", date="2026-12-16"),
                   dict(kind="extra", date="2026-12-18", note="PRIVATE")]
        fixture = {name: dict(AREAS[name], rules=[("Miercuri", ["black"])])
                   for name in ("veresti", "hancea")}
        with patch.dict(AREAS, fixture), patch.dict(CHANGES, {("veresti", ("black",)): changes}):
            feeds = build_feeds(NOW)
        feed = feeds["veresti"]
        self.assertEqual([(p["date"], p["change"]) for p in feed["pickups"]
                          if p["bins"] == ["black"]][:3],
                         [("2026-12-17", "move"), ("2026-12-18", "extra"), ("2026-12-23", None)])
        self.assertEqual(feeds["hancea"]["pickups"][0]["date"], "2026-12-16")
        self.assertNotIn("PRIVATE", json.dumps(feed))

    def test_separate_calendars(self):
        feed = build("veresti", NOW)
        for scope in ("door", "point"):
            ics = calendar(feed, "veresti", scope)
            events = Calendar.from_ical(ics).walk("VEVENT")
            self.assertTrue(events)
            self.assertEqual(len(events), len({e["uid"] for e in events}))
            for event in events:
                self.assertEqual(event["dtend"].dt - event["dtstart"].dt, timedelta(days=1))
                self.assertEqual("sticlă" in event["summary"], scope == "point")

    def test_unknown_schedule_fails_closed(self):
        with self.assertRaises(ValueError):
            pattern("Miercuri · doar în prima lună")
        with patch.dict(CHANGES, {("veresti", ("wet",)): []}), self.assertRaises(ValueError):
            build_feeds(NOW)
        with patch.dict(CHANGES, {("fundu-moldovei", ("blue", "yellow")): []}), self.assertRaises(ValueError):
            build_feeds(NOW)
