# Author: Sadiye Gök
# Step 3 of the route loader:
# read the plane codes of each route in routes.dat (last column, e.g. "738 320")
# and link them to the plane table in route_plane.
# Run it from the repo folder:  python load/load_route_plane.py
# The route and plane tables must be loaded first.
import csv
import os

import mysql.connector
from dotenv import load_dotenv

# read the database settings from the .env file (same as the other loaders)
load_dotenv()

db_password = os.getenv("DB_PASSWORD")
if not db_password:
    raise ValueError("DB_PASSWORD not found. Please check your .env file.")

DB_CONFIG = {
    "database": os.getenv("DB_NAME", "openflights_db"),
    "user": os.getenv("DB_USER", "root"),
    "password": db_password,
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
}

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "routes.dat")


def load_route_plane():
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    # do not load twice
    cur.execute("SELECT COUNT(*) FROM route_plane")
    if cur.fetchone()[0] > 0:
        print("The route_plane table is not empty. Delete the old rows first:")
        print("    DELETE FROM route_plane;")
        conn.close()
        return

    # plane code -> plane_id
    # a few codes belong to more than one plane (e.g. ER3): we do not guess, we skip them
    cur.execute("SELECT plane_id, iata_code FROM plane WHERE iata_code IS NOT NULL")
    planes_of_code = {}
    for plane_id, code in cur.fetchall():
        planes_of_code.setdefault(code, []).append(plane_id)
    plane_ids = {code: ids[0] for code, ids in planes_of_code.items() if len(ids) == 1}
    shared_codes = {code for code, ids in planes_of_code.items() if len(ids) > 1}

    # (airline, source, destination) -> route_id, for the routes that are in the database
    cur.execute("SELECT route_id, airline_id, source_airport_id, dest_airport_id FROM route")
    route_ids = {}
    for route_id, airline_id, source_id, dest_id in cur.fetchall():
        route_ids[(airline_id, source_id, dest_id)] = route_id

    rows_read = 0
    rows_without_route = 0
    rows_without_code = 0
    codes_found = 0
    codes_not_found = 0
    codes_shared = 0
    unknown_codes = set()
    pairs = set()  # a set: the same route and plane pair is added only once

    with open(DATA_PATH, encoding="utf-8") as f:
        for row in csv.reader(f):
            rows_read += 1

            # find the route of this row in the database
            if row[3] == "\\N" or row[5] == "\\N":
                rows_without_route += 1
                continue
            airline_id = None if row[1] == "\\N" else int(row[1])
            key = (airline_id, int(row[3]), int(row[5]))
            route_id = route_ids.get(key)
            if route_id is None:
                rows_without_route += 1  # this route was skipped by load_routes.py
                continue

            codes = row[8].split()
            if not codes:
                rows_without_code += 1
                continue

            for code in codes:
                if code in shared_codes:
                    codes_shared += 1
                    continue
                plane_id = plane_ids.get(code)
                if plane_id is None:
                    codes_not_found += 1
                    unknown_codes.add(code)
                else:
                    codes_found += 1
                    pairs.add((route_id, plane_id))

    # insert 1000 rows at a time
    sql = "INSERT INTO route_plane (route_id, plane_id) VALUES (%s, %s)"
    pairs = sorted(pairs)
    for i in range(0, len(pairs), 1000):
        cur.executemany(sql, pairs[i:i + 1000])
    conn.commit()

    cur.execute("SELECT COUNT(DISTINCT route_id) FROM route_plane")
    routes_with_plane = cur.fetchone()[0]

    print("Rows in routes.dat:", rows_read)
    print("Rows whose route is not in the route table:", rows_without_route)
    print("Rows without plane codes:", rows_without_code)
    print("Plane codes found in the plane table:", codes_found)
    print("Plane codes not found:", codes_not_found, "(", len(unknown_codes), "different codes )")
    print("Codes skipped - used by more than one plane:", codes_shared, "(", ", ".join(sorted(shared_codes)), ")")
    print("Inserted route_plane rows:", len(pairs))
    print("Routes with at least one plane:", routes_with_plane)

    cur.close()
    conn.close()


if __name__ == "__main__":
    load_route_plane()