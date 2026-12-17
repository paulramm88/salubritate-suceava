import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta

from icalendar import Calendar
from generate import AREAS, build, build_feeds, calendar, dates, pattern
from county import CHANGES, LOT, VERESTI_URL
from operators import coverage

NOW = datetime.fromisoformat("2026-12-15T22:15:00+00:00")


class Tests(unittest.TestCase):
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
                self.assertEqual("green" in actual, area["uat"] in {"Liteni", "Salcea", "Verești"})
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

    def test_distinct_routes(self):
        def first(slug, key):
            return next(p["date"] for p in build(slug, NOW)["pickups"] if key in p["bins"])
        self.assertEqual(first("prelipca", "black"), "2026-12-22")
        self.assertEqual(first("salcea", "black"), "2026-12-16")
        self.assertEqual(first("plopeni", "black"), "2026-12-17")
        self.assertEqual(first("mihoveni", "blue"), "2026-12-29")
        self.assertEqual(first("sfantu-ilie", "blue"), "2026-12-17")
        self.assertEqual(first("liteni", "green"), "2026-12-19")
        self.assertEqual(first("suceava-depoului", "wet"), "2026-12-21")

    @patch.dict(CHANGES, clear=True)
    def test_veresti_villages(self):
        residuals = {"bursuceni": 1, "corocaiesti": 1, "veresti": 3, "hancea": 3}
        self.assertEqual({k for k, v in AREAS.items() if v["uat"] == "Verești"}, set(residuals))
        # The local date is already Wednesday in Romania. This window includes ISO weeks 53 and 1.
        start = NOW.date() + timedelta(days=1)
        for slug, weekday in residuals.items():
            feed = build(slug, NOW)
            self.assertEqual((feed["source"], feed["point_source"]), (VERESTI_URL, VERESTI_URL))
            expected = []
            for i in range(120):
                day = start + timedelta(days=i)
                odd = day.isocalendar().week % 2
                if day.isoweekday() == weekday:
                    expected.append((str(day), "door", ["black"]))
                if day.isoweekday() == 2 and odd:
                    expected.append((str(day), "door", ["blue", "yellow"]))
                if day.isoweekday() == 4 and not odd:
                    expected.append((str(day), "point", ["green"]))
            self.assertEqual([(p["date"], p["scope"], p["bins"]) for p in feed["pickups"]], expected)

    @patch.dict(CHANGES, clear=True)
    def test_iso_week_and_adjustments(self):
        self.assertEqual([d.isoformat() for d in dates("Marți · Săptămâni impare", NOW.date())][:3],
                         ["2026-12-15", "2026-12-29", "2027-01-05"])
        changes = [dict(kind="move", date="2026-12-09", to="2026-12-17"),
                   dict(kind="cancel", date="2026-12-16"),
                   dict(kind="extra", date="2026-12-18", note="PRIVATE")]
        with patch.dict(CHANGES, {("veresti", ("black",)): changes}):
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
