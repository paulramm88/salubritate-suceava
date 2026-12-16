"""Compare reviewed route data with the published tables, without auto-approving changes."""
from html import unescape
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from pypdf import PdfReader

from county import CITY_URL, LOT_URL, LOT, WEEK, slugify


def read_lot(data):
    cells = []

    def collect(text, cm, tm, *args):
        if text.strip():
            cells.append((text.strip(), tm[4], tm[5]))

    PdfReader(BytesIO(data)).pages[0].extract_text(visitor_text=collect)
    headers = sorted((x, text) for text, x, y in cells if text in ("Rez", "H/Cart", "Pl/Met"))
    if [text for x, text in headers] != ["Rez", "H/Cart", "Pl/Met"] * 12:
        raise ValueError("Format nou al coloanelor de colectare")
    rows = []
    for label, x, y in cells:
        if x >= headers[0][0] or label == "DA":
            continue
        marks = [xx for text, xx, yy in cells if text == "DA" and abs(yy-y) < 1]
        if marks:
            cols = {min(range(36), key=lambda i: abs(headers[i][0]-xx)) for xx in marks}
            rows.append((slugify(label), cols))
    return rows


def verify_lot(data):
    rows = read_lot(data)
    if len(rows) != len(LOT):
        raise ValueError("Numărul de rânduri din grafic s-a schimbat")
    for (uat, names, black, recycling, parity), (label, cols) in zip(LOT, rows, strict=True):
        expected = {(black - 1) * 3 + offset for offset in (0, 18)}
        for offset in {"even": [0], "odd": [18], "all": [0, 18]}[parity]:
            expected.update((recycling - 1) * 3 + offset + i for i in [1, 2])
        name = slugify(names[0] if names else uat)
        if name == "sfantu-ilie":
            name = "sf-ilie"
        if not (label == name or label.startswith(name + "-")) or cols != expected:
            raise ValueError(f"Verifică graficul pentru {uat} / {label}")


def read_city(text):
    rows = re.findall(r'<td class="column-2">([^<]+)</td>\s*<td class="column-3">([^<]+)</td>'
                      r'\s*<td class="column-4">([^<]+)</td>', text)
    if "fracția umedă" not in text or not rows:
        raise ValueError("Format nou pentru municipiu")
    result = {}
    seen = {}
    for street, first, second in rows:
        street = unescape(street).strip()
        day = first.strip().capitalize()
        if day not in WEEK or first != second or seen.get(street, day) != day:
            raise ValueError(f"Verifică strada {street}")
        if street not in seen:
            result.setdefault(day, []).append(street)
            seen[street] = day
    return result


def read(url):
    with urlopen(Request(url, headers={"User-Agent": "Salubritate-Suceava/1.0 contact github.com/paulramm88/salubritate-suceava"}), timeout=45) as response:
        return response.read()


if __name__ == "__main__":
    verify_lot(read(LOT_URL))
    if read_city(read(CITY_URL).decode()) != json.loads(Path("streets.json").read_text(encoding="utf-8")):
        raise ValueError("Verifică traseele din municipiul Suceava")
    print("Graficele verificate corespund surselor.")
