# Author: Cansu Kurtulan
# Import aircraft-route relationships from OpenFlights.

import csv
from pathlib import Path
from collections import defaultdict, Counter
from web.db import get_cursor

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "routes.dat"


def load_route_planes():
    plane_map = defaultdict(list)
    route_map = {}
    relationships = set()

    unknown_codes = Counter()
    ambiguous_codes = Counter()
    unmatched_routes = 0
    missing_equipment = 0

    with get_cursor(commit=True) as cur:

        # Build aircraft lookup by IATA code.
        cur.execute("""
            SELECT plane_id, iata_code
            FROM plane
            WHERE iata_code IS NOT NULL
        """)

        for row in cur.fetchall():
            plane_map[row["iata_code"]].append(row["plane_id"])

        # Build route lookup using the original route identifiers.
        cur.execute("""
            SELECT route_id, airline_id,
                   source_airport_id, dest_airport_id
            FROM route
        """)

        for row in cur.fetchall():
            key = (
                row["airline_id"],
                row["source_airport_id"],
                row["dest_airport_id"]
            )
            route_map[key] = row["route_id"]

        if not plane_map or not route_map:
            raise RuntimeError("Load planes and routes first.")

        # Read equipment codes from the original dataset.
        with open(DATA_PATH, encoding="utf-8") as f:
            for row in csv.reader(f):

                if len(row) < 9:
                    continue

                try:
                    airline_id = (
                        None if row[1] == r"\N"
                        else int(row[1])
                    )

                    source_id = int(row[3])
                    dest_id = int(row[5])

                except ValueError:
                    unmatched_routes += 1
                    continue

                key = (airline_id, source_id, dest_id)
                route_id = route_map.get(key)

                if route_id is None:
                    unmatched_routes += 1
                    continue

                equipment = row[8].strip().upper()

                if equipment in ("", r"\N", "-"):
                    missing_equipment += 1
                    continue

                for code in equipment.split():

                    matches = plane_map.get(code, [])

                    if not matches:
                        unknown_codes[code] += 1
                        continue

                    if len(matches) > 1:
                        ambiguous_codes[code] += 1
                        continue

                    relationships.add((route_id, matches[0]))

        # Avoid inserting existing relationships.
        cur.execute("SELECT route_id, plane_id FROM route_plane")

        existing = {
            (row["route_id"], row["plane_id"])
            for row in cur.fetchall()
        }

        new_rows = sorted(relationships - existing)

        sql = """
            INSERT INTO route_plane (route_id, plane_id)
            VALUES (%s, %s)
        """

        for i in range(0, len(new_rows), 1000):
            cur.executemany(sql, new_rows[i:i + 1000])

        cur.execute("SELECT COUNT(*) AS total FROM route_plane")
        total = cur.fetchone()["total"]

    print("ROUTE-PLANE IMPORT COMPLETED")
    print("Inserted relationships:", len(new_rows))
    print("Existing relationships skipped:",
          len(relationships & existing))
    print("Total relationships:", total)
    print("Unmatched route rows:", unmatched_routes)
    print("Missing equipment rows:", missing_equipment)
    print("Unknown equipment codes:", dict(unknown_codes))
    print("Ambiguous equipment codes:", dict(ambiguous_codes))


if __name__ == "__main__":
    load_route_planes()
