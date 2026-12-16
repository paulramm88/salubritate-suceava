"""Build read-only public household feeds for Suceava county."""
from html import escape
from county import areas, GLASS
from operators import coverage
import json
import re
import unicodedata
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event

SOURCE = "https://veresti.pauldunraid.ro/api/state"
ZONE = ZoneInfo("Europe/Bucharest")
AREAS = areas()
DAYS = ("luni", "marti", "miercuri", "joi", "vineri", "sambata", "duminica")
BINS = {"black": "Neagră · reziduale", "blue": "Albastră · hârtie și carton",
        "yellow": "Galbenă · plastic și metal", "green": "Verde · sticlă la punct",
        "wet": "Deșeuri menajere · fracția umedă"}
HORIZON = 120


def fetch_items():
    request = Request(SOURCE, headers={"Accept": "application/json",
                                      "User-Agent": "Salubritate-Suceava/1.0 (Home Assistant calendar)"})
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)
    return payload["data"]["items"]


def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.lower().strip())
                   if not unicodedata.combining(c))


def pattern(body):
    """Only expand weekday rules supported by the public calendar."""
    period, _, note = normalized(body).partition("·")
    period, note = period.strip(), note.strip()
    parity = {"saptamani impare": 1, "saptamani pare": 0}.get(note)
    if note and parity is None and not re.fullmatch(r"(pubela|containerul|sacul) [a-z-]+", note):
        raise ValueError("Regulă de colectare necunoscută")
    if period == "zilnic":
        return set(range(7)), parity
    span = re.split(r"\s*[-–—]\s*", period)
    if len(span) == 2:
        first, last = map(DAYS.index, span)
        return {(first + i) % 7 for i in range((last - first) % 7 + 1)}, parity
    return {DAYS.index(d) for d in re.split(r"\s*,\s*|\s+si\s+", period)}, parity


def dates(row, start):
    weekdays, parity = pattern(row["body"])
    end = start + timedelta(days=HORIZON)
    result = {day: None for i in range(HORIZON)
              if (day := start + timedelta(days=i)).weekday() in weekdays
              and (parity is None or day.isocalendar().week % 2 == parity)}
    # Remove all original dates first so that moves can cross each other.
    changes = row.get("collectionChanges", [])
    for change in changes:
        if change["kind"] not in ("move", "extra", "cancel"):
            raise ValueError("Modificare necunoscută")
        if change["kind"] != "extra":
            result.pop(date.fromisoformat(change["date"]), None)
    for change in changes:
        if change["kind"] == "cancel":
            continue
        moved = change["kind"] == "move"
        day = date.fromisoformat(change["to" if moved else "date"])
        if start <= day < end:
            result[day] = "move" if moved else "extra"
    return result


def scheduled(day, rule, operator):
    if operator == "Rotmac-Eco" and (day.month, day.day) in {
        (4, 12), (4, 13), (6, 1), (8, 15), (12, 25)
    }:
        return False
    if rule.get("first"):
        return day.day <= 7
    if "phase" in rule:
        june = date(day.year - int(day.month < 6), 6, 1)
        return (day - june).days // 7 % 2 == rule["phase"]
    if "anchor" in rule:
        delta = (day - date.fromisoformat(rule["anchor"])).days
        return delta >= 0 and delta % 14 == 0
    if "only" in rule:
        return day.isoformat() == rule["only"]
    return True


def build(items, slug, now):
    area = AREAS[slug]
    village = area["name"]
    if area["rules"] is not None:
        items = [dict(type="Colectare", village=village, body=body, bins=bins,
                      schedule=extra[0] if extra else {},
                      collectionScope="point" if bins == ["green"] else "door")
                 for body, bins, *extra in area["rules"]]
    start = now.astimezone(ZONE).date()
    pickups = []
    for row in items:
        if (row.get("type") != "Colectare" or row.get("closed") or row.get("street")
                or row.get("village") not in (village, "Toată comuna")):
            continue
        scope = row.get("collectionScope", "door")
        if area["rules"] is not None:
            scope = row["schedule"].get("scope", scope)
        if scope not in ("door", "point"):
            continue
        bins = [key for key in BINS if key in row["bins"]]
        if not bins or set(bins) != set(row["bins"]):
            raise ValueError("Recipient necunoscut")
        for day, change in dates(row, start).items():
            if area["rules"] is not None and not scheduled(day, row["schedule"], area["operator"]):
                continue
            pickup = {"date": day.isoformat(), "scope": scope, "bins": bins, "change": change}
            if "published_through" in area:
                pickup["projected"] = pickup["date"] > area["published_through"]
            pickups.append(pickup)
    pickups.sort(key=lambda p: (p["date"], p["scope"], p["bins"]))
    if not any(p["scope"] == "door" for p in pickups):
        raise ValueError(f"Programul lipsește pentru {village}")
    return {"version": 1, "village": village, "timezone": ZONE.key,
            "generated_at": now.astimezone(UTC).isoformat(timespec="seconds"),
            "through": (start + timedelta(days=HORIZON - 1)).isoformat(),
            "uat": area["uat"], "id": slug, "source": area["source"],
            **metadata(area),
            "point_source": GLASS.get(area["uat"], (None, area["source"]))[1]
                if any(p["scope"] == "point" for p in pickups) else None,
            "labels": {b: ("Verde · sticlă la poartă" if b == "green" and any(
                b in p["bins"] and p["scope"] == "door" for p in pickups) else label)
                for b, label in BINS.items() if any(b in p["bins"] for p in pickups)},
            "pickups": pickups}


def metadata(area):
    return {k: area[k] for k in ("operator", "lot", "sources", "note", "streets",
                                  "published_through") if k in area}


def calendar(feed, slug, scope):
    cal = Calendar()
    cal.add("prodid", "-//Salubritate Suceava//Colectare//RO")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", f"{feed.get('operator', 'Ritmic')} · {feed['village']} · " +
            ("Gospodării" if scope == "door" else "Puncte de colectare"))
    for pickup in feed["pickups"]:
        if pickup["scope"] != scope:
            continue
        day = date.fromisoformat(pickup["date"])
        event = Event()
        key = "-".join(pickup["bins"])
        event.add("uid", f"{slug}-{scope}-{day}-{key}@paulramm88.github.io")
        event.add("dtstamp", datetime.fromisoformat(feed["generated_at"]))
        event.add("dtstart", day)
        event.add("dtend", day + timedelta(days=1))
        event.add("location", feed["village"])
        event.add("transp", "TRANSPARENT")
        summary = " / ".join(feed["labels"][b] for b in pickup["bins"])
        if pickup.get("projected"):
            summary += " (estimare)"
        event.add("summary", summary)
        if pickup["change"]:
            event.add("description", "Ridicare mutată" if pickup["change"] == "move"
                      else "Ridicare suplimentară")
        cal.add_component(event)
    return cal.to_ical()


def write_feeds(feeds, now, target):
    target.mkdir(parents=True, exist_ok=True)
    links = {}
    directory = coverage(AREAS)
    catalog = []
    for slug, feed in feeds.items():
        feed = {**feed, **metadata(AREAS[slug])}
        (target / f"{slug}.json").write_text(json.dumps(feed, ensure_ascii=False, indent=2)
                                             + "\n", encoding="utf-8")
        (target / f"{slug}.ics").write_bytes(calendar(feed, slug, "door"))
        point = target / f"{slug}-punct.ics"
        glass = "—"
        if feed["point_source"]:
            point.write_bytes(calendar(feed, slug, "point"))
            glass = f'<a href="v1/{slug}-punct.ics">Sticlă</a>'
        else:
            point.unlink(missing_ok=True)
        name, uat = feed["village"], feed["uat"]
        catalog.append({"id": slug, "name": name, "uat": uat, "bins": list(feed["labels"]),
                        **metadata(AREAS[slug]),
                        "source": feed["source"], "point_source": feed["point_source"]})
        description = "Fracție umedă" if uat == "Suceava" else "La poartă"
        label = name if name.startswith(uat) else f"{name} · {uat}"
        details = escape(feed.get("note", ""))
        if feed.get("streets"):
            details += '<details><summary>Străzi</summary>' + escape(", ".join(feed["streets"])) + '</details>'
        operator = escape(feed["operator"])
        links[slug] = (f'<tr data-uat="{escape(uat)}" data-op="{operator}"><th scope="row">{escape(label)}'
                       f'<small><a href="{escape(feed["source"])}">{operator}</a> {details}</small></th>'
                       f'<td><a href="v1/{slug}.ics">{description}</a></td><td>{glass}</td>'
                       f'<td><a href="v1/{slug}.json">JSON</a></td></tr>')
    (target / "coverage.json").write_text(json.dumps(directory, ensure_ascii=False, indent=2)
                                          + "\n", encoding="utf-8")
    rows = []
    for entry in directory:
        if entry["routes"]:
            rows.extend(links[key] for key in entry["routes"])
            continue
        uat, operator = escape(entry["uat"]), escape(entry["operator"])
        info = "Fără grafic verificat"
        if entry["status"] == "historical":
            info = "Grafic expirat din iunie 2025"
        source = escape(entry.get("municipality", entry["source"]))
        rows.append(f'<tr data-uat="{uat}" data-op="{operator}"><th>{uat}'
                    f'<small><a href="{source}">{operator}</a> · {info}</small></th>'
                    '<td colspan="3">Program manual în Home Assistant</td></tr>')
    (target / "index.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2)
                                       + "\n", encoding="utf-8")
    options = "".join(f'<option>{escape(row["uat"])}</option>' for row in directory)
    operators = "".join(f'<option>{escape(op)}</option>' for op in sorted({r["operator"] for r in directory}))
    page = Path("index.html").read_text(encoding="utf-8")
    page = page.replace("<!-- operators -->", operators)
    page = page.replace("<!-- options -->", options).replace("<!-- feeds -->", "\n".join(rows)).replace(
        "<!-- updated -->", now.astimezone(ZONE).strftime("%d.%m.%Y, %H:%M"))
    (target.parent / "index.html").write_text(page, encoding="utf-8")


def previous_feed(slug):
    url = f"https://paulramm88.github.io/salubritate-suceava/v1/{slug}.json"
    with urlopen(url, timeout=15) as response:
        feed = json.load(response)
    if feed["id"] != slug or feed["village"] != AREAS[slug]["name"]:
        raise ValueError("Wrong village in previous deployment")
    return feed


def build_feeds(now):
    civic = [slug for slug, area in AREAS.items() if area["rules"] is None]
    try:
        items = fetch_items()
        live = {slug: build(items, slug, now) for slug in civic}
    except (OSError, ValueError, TypeError, KeyError):
        # Never give a cached feed a fresh timestamp. HA enforces the original 48h limit.
        print("::warning::Verești indisponibil. Se păstrează ultimele fișiere ale comunei.")
        live = {slug: previous_feed(slug) for slug in civic}
    return {slug: live[slug] if slug in live else build([], slug, now) for slug in AREAS}


def generate():
    now = datetime.now(UTC)
    feeds = build_feeds(now)
    write_feeds(feeds, now, Path("public/v1"))


if __name__ == "__main__":
    generate()
