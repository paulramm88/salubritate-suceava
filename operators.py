"""Household routes by operator. Day numbers follow ISO weekdays, starting on Monday."""
import json
from collections import defaultdict
from pathlib import Path

from county import WEEK, slugify

ROOT = Path(__file__).parent
MAP = "https://esitreabata.ro/grafic-de-colectare/"
ROT = "https://rotmac.ro/program-colectare/"
LOT1 = "https://www.monitorulsv.ro/comunicat-de-presa_d68093/"
FRI = {1: "https://servicii.fritehnic.ro/wp-content/uploads/2025/05/grafic-colectare-lot-1-270525.pdf",
       4: "https://servicii.fritehnic.ro/wp-content/uploads/2025/05/grafic-colectare-lot-4-270525.pdf"}
CITY = {
    "Fălticeni": ["https://www.falticeni.ro/wp-content/uploads/2026/05/grafic-de-colectare-REZIDUAL_UAT-Falticeni.pdf",
                  "https://www.falticeni.ro/wp-content/uploads/2026/05/grafic_de_colectare_RECICLABIL_PM_HC_UAT_Falticeni.pdf"],
    "Gura Humorului": ["https://primariagurahumorului.ro/wp-content/uploads/2026/03/Deseuri-reziduale.pdf",
                       "https://primariagurahumorului.ro/wp-content/uploads/2026/03/Deseuri-reciclabile.pdf"],
    "Câmpulung Moldovenesc": ["https://campulungmoldovenesc.ro/actualitate/2026-anunturi-salubrizarecolectarea-separat%C4%83-a-de%C8%99eurilor"],
    "Vatra Dornei": ["https://primariavatradornei.ro/wp-content/uploads/2025/07/GRAFIC-DE-COLECTARE-DESEURI-%E2%80%93-MUNICIPIUL-VATRA-DORNEI.pdf"],
}
DIASIL = {
    "Baia": "135", "Bogdănești": "13", "Boroaia": "123", "Cacica": "3",
    "Capu Câmpului": "4", "Cornu Luncii": "135", "Dolhasca": "1234", "Dolhești": "13",
    "Drăgușeni": "13", "Fântâna Mare": "2", "Forăști": "245", "Frasin": "345",
    "Hârtop": "24", "Horodniceni": "245", "Mălini": "135", "Mănăstirea Humorului": "3",
    "Ostra": "4", "Păltinoasa": "12", "Pârteștii de Jos": "5", "Poieni-Solca": "2",
    "Preutești": "24", "Rădășeni": "24", "Râșca": "24", "Slatina": "12", "Solca": "4",
    "Stulpicani": "134", "Vadu Moldovei": "45", "Valea Moldovei": "5",
}
# June 2025 is historical evidence only. Never expand these into recurring events.
REFERENCE = {
    1: {"Siret": None, "Milișăuți": 5, "Bălcăuți": 2, "Burla": 2, "Horodnic de Jos": 3,
        "Calafindești": 2, "Grămești": 4, "Grănicești": 3, "Mușenița": 4, "Șerbăuți": 2,
        "Arbore": 5, "Ulma": 5, "Zamostea": 1, "Gălănești": 1},
    4: {"Moldovița": 5, "Vatra Moldoviței": 3, "Sadova": 3, "Vama": 5, "Frumosu": 2,
        "Ciocănești": 3, "Fundu Moldovei": 3, "Breaza": 2, "Cârlibaba": 5,
        "Moldova-Sulița": 2, "Izvoarele Sucevei": 1, "Iacobeni": 5, "Coșna": 2,
        "Dorna Arini": 1, "Crucea": 5, "Poiana Stampei": 3, "Șaru Dornei": 1,
        "Panaci": 3, "Broșteni": None},
}
TOWNS = {
    "Vicovu de Jos": "https://www.primariavicovudejos.ro/",
    "Frătăuții Noi": "https://www.primaria-fratautii-noi.ro/anunturi",
    "Frătăuții Vechi": "https://www.primariafratautiivechi.ro/",
    "Dornești": "https://primariadornesti.ro/toate-documentele/",
    "Iaslovăț": "https://comunaiaslovat.ro/anunturi/",
    "Satu Mare": "https://primariasatumaresv.ro/",
    "Voitinel": "https://www.comunavoitinel.ro/",
}
BLACK = ["black"]
BOTH = ["blue", "yellow"]
GURA_HUMORULUI_HOLIDAY_NOTICE = (
    "https://primariagurahumorului.ro/anunt-diasil-informare-desfasurare-activitate-in-perioada-sarbatorilor-de-iarna/"
)
GURA_HUMORULUI_FRIDAY_MOVES = {
    ("black",): ("2026-12-21", "2026-12-28"),
    ("blue", "yellow"): ("2026-12-22", "2026-12-29"),
}


def additional_routes():
    def route(uat, operator, lot, source, rules, suffix="", **kwargs):
        name = f"{uat} · {suffix}" if suffix else uat
        return slugify(name), dict(name=name, uat=uat, operator=operator, lot=lot,
                                   source=source, rules=rules, **kwargs)

    bilca = "https://primaria-bilca.ro/wp-content/uploads/2025/08/"
    yield route("Bilca", "Mitrofan", 1, bilca + "ANUNT-COLECTARE-DESEURI.pdf",
                [("Vineri", BLACK), ("Miercuri", ["green"], {"first": True, "scope": "door"})],
                sources=[bilca + "ANUNT-COLECTARE-DESEURI.pdf", bilca + "Grafic-colectare-scaled.jpg"],
                note="Grafic din 2025. Sticlă la poartă în prima miercuri a lunii. "
                     "Lipsește reperul pentru alternanța hârtiei și plasticului.")
    yield route("Calafindești", "Fritehnic", 1,
                "https://www.comunacalafindesti.ro/wp-content/uploads/2026/12/Grafic_colectare_deseuri_decembrie_2026.jpg",
                [("Marți", BLACK), ("Miercuri", BOTH, {"anchor": "2026-12-02"}),
                 ("Miercuri", ["green"], {"anchor": "2026-12-02"})],
                published_through="2026-12-31",
                note="După decembrie 2026 se continuă intervalul de 14 zile din grafic.")
    yield route("Grămești", "Fritehnic", 1,
                "https://www.facebook.com/photo/?fbid=122189114666709057",
                [("Joi", BLACK), ("Luni", BOTH, {"anchor": "2026-11-02"}),
                 ("Luni", ["green"], {"anchor": "2026-11-02"})],
                published_through="2026-11-30",
                note="După noiembrie 2026 se continuă intervalul de 14 zile din grafic.")
    yield route("Grănicești", "Fritehnic", 1,
                "https://comunagranicesti.ro/wp-content/uploads/site/Anunturi/2026/Grafic%20de%20colectare%20de%C8%99euri%20luna%20decembrie%202026.pdf",
                [("Miercuri", BLACK), ("Joi", ["blue"], {"anchor": "2026-12-03"}),
                 ("Joi", ["yellow"], {"anchor": "2026-12-10"}),
                 ("Joi", ["green"], {"anchor": "2026-12-10"})],
                published_through="2026-12-31",
                note="După decembrie 2026 se continuă alternanța de 14 zile din grafic.")
    yield route("Fundu Moldovei", "Fritehnic", 4,
                "https://www.facebook.com/photo/?fbid=3346394782417688",
                [("Miercuri", BLACK), ("Joi", BOTH, {"only": "2026-12-10"}),
                 ("Joi", BOTH, {"only": "2026-12-24"})],
                published_through="2026-12-31", sources=[
                    "https://www.facebook.com/photo/?fbid=3346394782417688", FRI[4]],
                note="Reziduale miercurea în ambele grafice. După decembrie 2026 ziua este "
                     "estimată. Reciclabile doar la datele din afiș.")
    yield route("Moldovița", "Fritehnic", 4,
                "https://www.facebook.com/photo/?fbid=122186902436695805",
                [("Luni", BLACK), ("Vineri", ["blue"], {"anchor": "2026-12-04"}),
                 ("Vineri", ["yellow"], {"only": "2026-12-11"}),
                 ("Vineri", ["green"], {"only": "2026-12-11"})],
                published_through="2026-12-31",
                note="Din decembrie 2026. Hârtie la 14 zile. Pentru plastic, metal și sticlă "
                     "graficul indică vineri sau sâmbătă, cu o singură dată precisă.")
    yield route("Panaci", "Fritehnic", 4,
                "https://www.panaci.ro/grafic-colectare-deseuri-iulie-2026/",
                [("Sâmbătă", BLACK)], published_through="2026-07-31",
                note="Reziduale sâmbăta conform graficului începând din iulie 2026. "
                     "Verifică eventualele schimbări. Reciclarea are doar date istorice.")

    yield route("Milișăuți", "Fritehnic", 1,
                "https://www.facebook.com/photo/?fbid=958135249943708",
                [("Marți", ["yellow"]), ("Miercuri", ["blue"]), ("Vineri", BLACK)],
                note="Sticla se depune la puncte fixe. Primăria nu precizează ziua golirii.")
    yield route("Straja", "Mitrofan", 1,
                "https://www.facebook.com/photo/?fbid=759086620022556",
                [("Miercuri", BLACK)], published_through="2025-06-30",
                note="Estimare pentru menajer pe baza anunțului din iunie 2025. "
                     "Confirmă la primărie înainte de a activa notificările.")

    for day, zones in [
        ("Luni", ["Pădureni", "Ruina", "Zona industrială"]),
        ("Marți", ["Mănăstioara", "Ruși (Lațcu Vodă și străzile adiacente)"]),
        ("Miercuri", ["Alexandru cel Bun", "28 Noiembrie", "Dubovei", "Rogojeștilor", "Troița"]),
        ("Joi", ["Tatarcina (inclusiv Holgașul)", "Pinului", "Câmpului", "Sucevei"]),
    ]:
        for zone in zones:
            yield route("Siret", "Fritehnic", 1,
                        "https://www.facebook.com/photo/?fbid=1044328991298952",
                        [(day, BLACK), ("Luni", ["blue"]), ("Vineri", ["yellow"]),
                         ("Vineri", ["green"])], zone, published_through="2026-12-31",
                        note="Grafic 2026 pentru case. După 31 decembrie datele sunt estimate.")

    for i, zone in enumerate(["Bistriței Neagra", "Lungeni", "Cotârgași",
                              "Dârmoxa", "Frasin", "Holda și Holdița"], 1):
        first = i in (1, 4, 6)
        # The Thursday dates in the original contradict the odd/even headings.
        yield route("Broșteni", "Fritehnic", 4,
                    "https://www.facebook.com/primariaorasbrosteni/posts/pfbid0QD92qsVKFqLSdMmhDNDdswaf62cN2C6E3q3aUvDZatTiZBmu6MvVraNW7URhHiPcl",
                    [("Luni" if first else "Vineri", BLACK),
                     ("Marți · Săptămâni " + ("impare" if first else "pare"), ["blue"])],
                    f"R{i} · {zone}", published_through="2026-11-30",
                    note="Estimare după noiembrie 2026. Verifică traseul în tabel. "
                         "Zilele de joi pentru plastic, metal și sticlă sunt ambigue.")

    for zone, day in [("Est", "Luni"), ("Centru-Plai", "Marți"), ("Laura", "Miercuri"),
                      ("Bivolărie", "Vineri")]:
        yield route("Vicovu de Sus", "Mitrofan", 1,
                    "https://suceava-smartpress.ro/modificari-in-programul-de-colectare-a-deseurilor-la-vicovu-de-sus/",
                    [(day, BLACK), ("Joi", ["blue"]), ("Vineri", ["yellow"])], zone,
                    note="Program anunțat de primar în iunie 2025. Piața Centrală este exclusă.")

    for uat, days in DIASIL.items():
        for d in days:
            day = WEEK[int(d)-1]
            note = "Doar reziduale. Alternanța reciclării nu este confirmată."
            if len(days) > 1:
                note += " Selectează doar ziua traseului tău."
            yield route(uat, "Diasil Service", 3, MAP, [(day, BLACK)],
                        f"traseu {day.lower()}" if len(days) > 1 else "", note=note)

    streets = json.loads((ROOT / "radauti.json").read_text(encoding="utf-8"))
    for i, recycling in enumerate([3, 4, 5, 2, 1], 1):
        zone = f"Zona {i}"
        yield route("Rădăuți", "Rotmac-Eco", 1, ROT,
                    [(WEEK[i-1], BLACK), (WEEK[recycling-1], BOTH)], zone, streets=streets[zone])
    for uat, zone, black, recycling in [
        ("Marginea", "Ceramica", 2, 5), ("Marginea", "Havris", 3, 5),
        ("Marginea", "Satu Nou", 1, 5), ("Horodnic de Sus", "", 2, 3),
        ("Sucevița", "", 2, 4), ("Volovăț", "", 4, 5),
        ("Putna", "", 1, 6), ("Brodina", "", 1, 6),
    ]:
        day = WEEK[recycling-1]
        rules = [(WEEK[black-1], BLACK)]
        if uat in ("Brodina", "Putna"):
            rules.append((day, BOTH, {"phase": int(uat == "Brodina")}))
        else:
            rules += [(day, ["blue"], {"phase": 0}), (day, ["yellow"], {"phase": 1})]
        yield route(uat, "Rotmac-Eco", 1, ROT, rules, zone)

    yield route("Pojorâta", "Fritehnic", 4,
                "https://primariapojorata.ro/files/actualitateImagini/grafic-colectare-deseuri-decembrie-2026-pojorata.pdf",
                [("Luni", BLACK), ("Marți", BOTH, {"anchor": "2026-12-01"}),
                 ("Marți", ["green"], {"anchor": "2026-12-01"})],
                published_through="2026-12-31",
                note="De la 1 decembrie 2026. După decembrie se aplică ritmul anunțat de 14 zile.")
    yield route("Dorna Candrenilor", "Fritehnic", 4,
                "https://primaria-dornacandrenilor.ro/wp-content/uploads/2026/11/GRAFIC-DE-COLECTARE-DES%CC%A6EURI-%E2%80%93-COMUNA-DORNA-CANDRENILOR-LUNA-DECEMBRIE.pdf",
                [("Marți", BLACK), ("Vineri", ["blue"], {"only": "2026-12-18"}),
                 ("Vineri", ["yellow"], {"only": "2026-12-11"}),
                 ("Vineri", ["green"], {"only": "2026-12-11"})],
                published_through="2026-12-31",
                note="Reziduale săptămânal. Reciclabile și sticlă doar la datele din decembrie 2026.")

    for uat, groups in json.loads((ROOT / "cities.json").read_text(encoding="utf-8")).items():
        streets = defaultdict(lambda: {"r": [], "b": []})
        for key, names in groups.items():
            for street in names:
                streets[street][key[0]].append(int(key[1]))
        diasil = uat in ("Fălticeni", "Gura Humorului")
        for street, days in streets.items():
            # Do not infer the recycling sector when the street appears on two routes.
            for d in days["b"] or [None]:
                rules = [(WEEK[d-1], BLACK)] if d else []
                if uat == "Câmpulung Moldovenesc":
                    rules += [("Joi", ["blue"]), ("Vineri", ["yellow"]), ("Vineri", ["green"])]
                elif len(days["r"]) == 1:
                    recycling = days["r"][0]
                    if diasil:
                        rules.append((WEEK[recycling-1], BOTH))
                    else:
                        rules += [(WEEK[recycling-1], ["blue"]), (WEEK[recycling+1], ["yellow"])]
                suffix = street
                note = ""
                if len(days["b"]) > 1:
                    suffix += " · " + WEEK[d-1].lower()
                    note = "Stradă pe mai multe trasee. Verifică ziua pentru tronsonul tău."
                if not d:
                    note = "Doar reciclabile."
                elif len(days["r"]) != 1 and uat != "Câmpulung Moldovenesc":
                    note += " Doar reziduale."
                sources = CITY[uat]
                if uat == "Gura Humorului":
                    for index, (day, bins) in enumerate(rules):
                        if day == "Vineri":
                            moves = GURA_HUMORULUI_FRIDAY_MOVES[tuple(bins)]
                            rules[index] = (day, bins, {"changes": [
                                {"kind": "move", "date": original, "to": replacement}
                                for original, replacement in zip(("2026-12-25", "2027-01-01"), moves, strict=True)
                            ]})
                            sources = [*CITY[uat], GURA_HUMORULUI_HOLIDAY_NOTICE]
                yield route(uat, "Diasil Service" if diasil else "Fritehnic", 3 if diasil else 4,
                            CITY[uat][0 if d else -1], rules, suffix, sources=sources, note=note.strip())


def coverage(areas):
    directory = {}
    for slug, area in areas.items():
        uat = area["uat"]
        record = directory.setdefault(uat, dict(uat=uat, id=slugify(uat), lot=area["lot"],
                                               operator=area["operator"], status="published", routes=[]))
        record["routes"].append(slug)
    for lot, members in REFERENCE.items():
        for uat, day in members.items():
            if uat in directory:
                continue
            source = FRI[lot]
            if uat == "Frumosu":
                # The local sheet explicitly lists every Tuesday, unlike the lot table.
                source = "https://comunafrumosu.ro/wp-content/uploads/2025/06/FRUMOSU-1.pdf"
            directory[uat] = dict(uat=uat, id=slugify(uat), lot=lot, operator="Fritehnic",
                                  status="historical", routes=[], source=source,
                                  reference_month="2025-06", residual_weekday=day)
    for uat, url in TOWNS.items():
        directory[uat] = dict(uat=uat, id=slugify(uat), lot=1, operator="Mitrofan",
                              status="pending", routes=[], source=LOT1, municipality=url)
    return sorted(directory.values(), key=lambda row: row["id"])
