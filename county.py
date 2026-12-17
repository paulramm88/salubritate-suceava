"""Reviewed household schedules. One area per distinct locality in the Lot 2 table."""
import json
import re
from pathlib import Path
from unicodedata import combining, normalize

LOT_URL = "https://esitreabata.ro/estt2/wp-content/uploads/2025/05/GraficColectare_DeseuriMunicipale.pdf"
CITY_URL = "https://ritmic-com.ro/program-colectare-deseuri-urban-municipiul-suceava/"
VERESTI_URL = "https://comunaveresti.ro/wp-content/uploads/2026/03/27_Grafic_UATVeresti_Colectare_Deseuri.pdf"
WEEK = ("Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică")
SNAPSHOT = Path(__file__).with_name("ritmic.json")
DATA = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
if DATA["version"] != 1:
    raise ValueError("Format Ritmic necunoscut")
LOT, GLASS, STREETS = DATA["lot"], DATA["glass"], DATA["streets"]


def adjustments(data):
    result = {}
    for item in data["changes"]:
        key = item["route"], tuple(item["bins"])
        result.setdefault(key, []).append({k: item[k] for k in ("kind", "date", "to") if k in item})
    return result


CHANGES = adjustments(DATA)


def slugify(text):
    ascii_name = "".join(c for c in normalize("NFD", text.lower()) if not combining(c))
    return re.sub("[^a-z0-9]+", "-", ascii_name).strip("-")


def areas(data=DATA):
    from operators import additional_routes

    result = {}

    def add(key, name, uat, source, rules):
        if key in result:
            raise ValueError(f"Duplicate area {key}")
        result[key] = dict(name=name, uat=uat, source=source, rules=rules, operator="Ritmic",
                           lot=None if uat == "Suceava" else 2)

    for uat, names, residual, recycling, parity in data["lot"]:
        suffix = {"all": "", "even": " · Săptămâni pare", "odd": " · Săptămâni impare"}[parity]
        rules = [(WEEK[residual-1], ["black"]), (WEEK[recycling-1] + suffix, ["blue", "yellow"])]
        if uat in data["glass"]:
            rules.append((data["glass"][uat][0], ["green"]))
        source = VERESTI_URL if uat == "Verești" else LOT_URL
        for name in names or [uat]:
            add(slugify(name), name, uat, source, rules)

    for weekday, names in data["streets"].items():
        for street in names:
            add("suceava-" + slugify(street), "Suceava · " + street, "Suceava",
                CITY_URL, [(weekday, ["wet"])])
    for key, route in additional_routes():
        if key in result:
            raise ValueError(f"Duplicate area {key}")
        result[key] = route
    return dict(sorted(result.items(), key=lambda pair: (slugify(pair[1]["uat"]), pair[0])))
