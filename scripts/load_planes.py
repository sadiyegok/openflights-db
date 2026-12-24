# Author: Cansu Kurtulan
# Import aircraft data from the OpenFlights dataset.

import csv
from pathlib import Path

from web.db import get_cursor


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "planes.dat"

MANUFACTURERS = (
    "Aerospatiale/Alenia",
    "Aerospatiale",
    "British Aerospace",
    "De Havilland Canada",
    "De Havilland",
    "Fairchild Dornier",
    "Gulfstream/Rockwell",
    "Gulfstream Aerospace",
    "Gulfstream",
    "Hawker Siddeley",
    "McDonnell Douglas",
    "Pilatus Britten-Norman",
)


def clean_value(value):
    value = value.strip()

    if value in ("", r"\N", "-"):
        return None

    return value


def get_manufacturer(name):
    if name == "Concorde":
        return "BAC/Aerospatiale"

    for manufacturer in MANUFACTURERS:
        if name.startswith(manufacturer + " "):
            return manufacturer

    return name.split()[0]


def load_planes():
    inserted = 0
    skipped = 0

    with DATA_PATH.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)

        with get_cursor(commit=True) as cur:
            for row in reader:
                if len(row) != 3:
                    raise ValueError(f"Invalid dataset row: {row}")

                name = row[0].strip()
                manufacturer = get_manufacturer(name)
                iata_code = clean_value(row[1])
                icao_code = clean_value(row[2])

                cur.execute("""
                    SELECT plane_id
                    FROM plane
                    WHERE name = %s
                      AND iata_code <=> %s
                      AND icao_code <=> %s
                """, (name, iata_code, icao_code))

                existing = cur.fetchall()

                if existing:
                    skipped += 1
                    continue

                cur.execute("""
                    INSERT INTO plane
                        (name, manufacturer, iata_code, icao_code)
                    VALUES (%s, %s, %s, %s)
                """, (
                    name,
                    manufacturer,
                    iata_code,
                    icao_code
                ))

                inserted += 1

    print(f"Inserted aircraft: {inserted}")
    print(f"Existing aircraft skipped: {skipped}")


if __name__ == "__main__":
    load_planes()
