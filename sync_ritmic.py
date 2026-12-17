"""Refresh the local Ritmic snapshot before a Pages build. No remote code is loaded."""
import json
from datetime import date
from http.client import HTTPException
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from county import DATA, SNAPSHOT, WEEK, areas
from generate import AREAS, pattern

URL = "https://paulramm88.github.io/ritmic-suceava/v1/ritmic-rules.json"
LIMIT = 1024 * 1024


def validate(data):
    if set(data) != {"version", "lot", "glass", "streets", "changes"} or data["version"] != 1:
        raise ValueError("Format Ritmic necunoscut")
    if not isinstance(data["changes"], list) or not isinstance(data["lot"], list):
        raise ValueError("Date Ritmic incomplete")
    for uat, names, residual, recycling, parity in data["lot"]:
        if not isinstance(names, list) or parity not in ("all", "even", "odd"):
            raise ValueError("Regulă de colectare invalidă")
        if not all(type(day) is int and 1 <= day <= 7 for day in (residual, recycling)):
            raise ValueError("Zi invalidă")
    for day, streets in data["streets"].items():
        if day not in WEEK or not isinstance(streets, list):
            raise ValueError("Program municipal invalid")
    if set(data["glass"]) != set(DATA["glass"]):
        raise ValueError("Acoperirea pentru sticlă s-a schimbat")
    for rule, link in data["glass"].values():
        pattern(rule)
        if urlsplit(link).scheme != "https" or not urlsplit(link).hostname:
            raise ValueError("Sursă de date invalidă")

    # A timetable may change days, but cannot silently drop or reassign a route.
    routes = areas(data)
    if routes.keys() != AREAS.keys() or any(
        (row["operator"], row["uat"], row["name"]) !=
        (AREAS[key]["operator"], AREAS[key]["uat"], AREAS[key]["name"])
        for key, row in routes.items()
    ):
        raise ValueError("Identificatorii sau localitățile s-au schimbat")
    for item in data["changes"]:
        fields = {"route", "bins", "kind", "date"}
        if item["kind"] == "move":
            fields.add("to")
            date.fromisoformat(item["to"])
        if set(item) != fields or item["kind"] not in ("move", "extra", "cancel"):
            raise ValueError("Excepție necunoscută")
        date.fromisoformat(item["date"])
        route = routes[item["route"]]
        if route["operator"] != "Ritmic" or not any(item["bins"] == r[1] for r in route["rules"]):
            raise ValueError("Excepție în afara traseelor Ritmic")


def sync(target=SNAPSHOT):
    request = Request(URL, headers={"User-Agent": "Salubritate-Suceava/1.0", "Cache-Control": "no-cache"})
    try:
        with urlopen(request, timeout=25) as response:
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Fișier prea mare")
        data = json.loads(raw)
        validate(data)
    except (HTTPException, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as error:
        print(f"::warning::Sincronizare Ritmic indisponibilă ({type(error).__name__}). "
              "Se păstrează ultimul program local validat.")
        return False
    content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if target.read_text(encoding="utf-8") == content:
        print("Programul Ritmic este la zi.")
        return False
    temp = target.with_suffix(".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    temp.replace(target)
    print("Program Ritmic actualizat. Urmează verificarea calendarelor.")
    return True


if __name__ == "__main__":
    sync()
