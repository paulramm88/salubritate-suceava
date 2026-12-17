"""Reviewed household schedules. One area per distinct locality in the Lot 2 table."""
import json
import re
from pathlib import Path
from unicodedata import combining, normalize

LOT_URL = "https://esitreabata.ro/estt2/wp-content/uploads/2025/05/GraficColectare_DeseuriMunicipale.pdf"
CITY_URL = "https://ritmic-com.ro/program-colectare-deseuri-urban-municipiul-suceava/"
VERESTI_URL = "https://comunaveresti.ro/wp-content/uploads/2026/03/27_Grafic_UATVeresti_Colectare_Deseuri.pdf"
# Temporary changes by route ID and bin group, independent of the regular rules.
CHANGES = {}
GLASS = {
    "Verești": ("Joi · Săptămâni pare", VERESTI_URL),
    "Liteni": ("Sâmbătă", "https://primaria-liteni.ro/wp-content/uploads/2025/05/Grafic-colectare-deseuri.pdf"),
    "Salcea": ("Vineri", "https://primariasalcea.ro/media/2025%20-%20Anunturi/03_Grafic%20UAT%20Salcea%20-%20ridicare%20de%C8%99euri.pdf"),
}
WEEK = ("Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică")
# Council area, localities (empty = one timetable for the whole area),
# ISO weekday for residual waste, ISO weekday for recycling, recycling ISO weeks.
LOT = [
    ("Cajvana", (), 5, 6, "all"),
    ("Salcea", ("Văratec", "Prelipca"), 2, 5, "all"),
    ("Salcea", ("Salcea",), 3, 5, "all"),
    ("Salcea", ("Mereni", "Plopeni"), 4, 5, "all"),
    ("Liteni", (), 5, 1, "all"),
    ("Adâncata", (), 3, 4, "even"),
    ("Bălăceana", (), 5, 2, "even"),
    ("Bosanci", (), 5, 1, "even"),
    ("Berchișești", (), 1, 6, "even"),
    ("Dărmănești", (), 1, 3, "even"),
    ("Botoșana", (), 4, 5, "even"),
    ("Ipotești", ("Lisaura", "Tișăuți"), 3, 1, "odd"),
    ("Ipotești", ("Ipotești",), 4, 5, "odd"),
    ("Bunești", (), 2, 5, "even"),
    ("Șcheia", ("Șcheia",), 4, 2, "odd"),
    ("Șcheia", ("Mihoveni",), 6, 2, "odd"),
    ("Șcheia", ("Sfântu Ilie",), 1, 4, "odd"),
    ("Șcheia", ("Trei Movile",), 6, 2, "odd"),
    ("Șcheia", ("Florinta",), 6, 4, "odd"),
    ("Ciprian Porumbescu", (), 3, 6, "even"),
    ("Todirești", (), 3, 4, "even"),
    ("Comănești", (), 5, 6, "odd"),
    ("Udești", (), 2, 3, "odd"),
    ("Drăgoiești", (), 2, 3, "even"),
    ("Vulturești", (), 4, 2, "even"),
    ("Dumbrăveni", (), 4, 3, "odd"),
    ("Fântânele", (), 1, 2, "even"),
    ("Verești", ("Corocăiești", "Bursuceni"), 1, 2, "odd"),
    # Hancea follows the Wednesday route, confirmed locally.
    ("Verești", ("Verești", "Hancea"), 3, 2, "odd"),
    ("Hânțești", (), 5, 4, "even"),
    ("Ilișești", (), 3, 2, "even"),
    ("Mitocu Dragomirnei", (), 1, 6, "odd"),
    ("Pătrăuți", (), 2, 3, "even"),
    ("Moara", (), 5, 4, "odd"),
    ("Stroiești", (), 2, 6, "even"),
    ("Siminicea", (), 4, 3, "even"),
    ("Zvoriștea", (), 2, 1, "odd"),
]


def slugify(text):
    ascii_name = "".join(c for c in normalize("NFD", text.lower()) if not combining(c))
    return re.sub("[^a-z0-9]+", "-", ascii_name).strip("-")


def areas():
    from operators import additional_routes

    result = {}

    def add(key, name, uat, source, rules):
        if key in result:
            raise ValueError(f"Duplicate area {key}")
        result[key] = dict(name=name, uat=uat, source=source, rules=rules, operator="Ritmic",
                           lot=None if uat == "Suceava" else 2)

    for uat, names, residual, recycling, parity in LOT:
        suffix = {"all": "", "even": " · Săptămâni pare", "odd": " · Săptămâni impare"}[parity]
        rules = [(WEEK[residual-1], ["black"]), (WEEK[recycling-1] + suffix, ["blue", "yellow"])]
        if uat in GLASS:
            rules.append((GLASS[uat][0], ["green"]))
        source = VERESTI_URL if uat == "Verești" else LOT_URL
        for name in names or [uat]:
            add(slugify(name), name, uat, source, rules)

    streets = json.loads(Path(__file__).with_name("streets.json").read_text(encoding="utf-8"))
    for weekday, names in streets.items():
        for street in names:
            add("suceava-" + slugify(street), "Suceava · " + street, "Suceava",
                CITY_URL, [(weekday, ["wet"])])
    for key, route in additional_routes():
        if key in result:
            raise ValueError(f"Duplicate area {key}")
        result[key] = route
    return dict(sorted(result.items(), key=lambda pair: (slugify(pair[1]["uat"]), pair[0])))
