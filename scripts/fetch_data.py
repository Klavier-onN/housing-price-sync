"""Extract the 70-city month-on-month indices from an official NBS HTML page."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import Request, urlopen

from lxml import html


SOURCE_URL = "https://www.stats.gov.cn/sj/zxfb/202601/t20260119_1962319.html"
MONTH = "2025-12"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "city_month.csv"


def clean_city(value):
    return "".join(value.split())


def parse_index(value):
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid index: {value!r}") from exc
    if number < 80 or number > 120 or number.as_tuple().exponent < -1:
        raise ValueError(f"Unexpected month-on-month index: {value!r}")
    return f"{number:.1f}"


def parse_table(table):
    output = {}
    rows = table.xpath(".//tr")
    if len(rows) != 37:
        raise ValueError(f"Expected 2 header and 35 data rows; got {len(rows)}")
    for row in rows[2:]:
        cells = ["".join(cell.itertext()).strip() for cell in row.xpath("./td")]
        if len(cells) != 8:
            raise ValueError(f"Expected 8 cells per row; got {len(cells)}")
        for start in (0, 4):
            city = clean_city(cells[start])
            if not city or city in output:
                raise ValueError(f"Missing or duplicate city: {city!r}")
            output[city] = parse_index(cells[start + 1])
    if len(output) != 70:
        raise ValueError(f"Expected 70 cities; got {len(output)}")
    return output


def parse_page(page_bytes):
    tree = html.fromstring(page_bytes)
    tables = tree.xpath('//div[contains(concat(" ", normalize-space(@class), " "), " trs_editor_view ")]//table')
    if len(tables) < 2:
        raise ValueError("Could not locate the first two NBS tables")
    new = parse_table(tables[0])
    resale = parse_table(tables[1])
    if new.keys() != resale.keys():
        raise ValueError("New and resale city sets differ")
    return [{"month": MONTH, "city": city, "new_index": new[city], "resale_index": resale[city]}
            for city in sorted(new)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Use a locally saved NBS HTML page")
    args = parser.parse_args()
    if args.html:
        page = args.html.read_bytes()
    else:
        request = Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0 (educational data analysis)"})
        with urlopen(request, timeout=30) as response:
            page = response.read()
    rows = parse_page(page)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["month", "city", "new_index", "resale_index"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} cities to {OUTPUT}")


if __name__ == "__main__":
    main()
