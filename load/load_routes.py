# Step 2 of the route loader:
# read routes.dat, clean it and insert the routes into the route table.
# Run it from the repo folder:  python load/load_routes.py
# The airport and airline tables must be loaded first.
import csv
import math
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


def haversine_km(lat1, lon1, lat2, lon2):
    # distance between two points on the earth (Haversine formula)
    earth_radius_km = 6371
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * earth_radius_km * math.asin(math.sqrt(a))


def estimate_duration_min(distance_km):
    # average plane speed about 800 km/h + 30 minutes for take-off and landing
    return round(distance_km / 800 * 60) + 30


def load_routes():
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    # do not load twice
    cur.execute("SELECT COUNT(*) FROM route")
    if cur.fetchone()[0] > 0:
        print("The route table is not empty. Delete the old routes first:")
        print("    DELETE FROM route;")
        conn.close()
        return

    # airports that are really in the database (with their coordinates)
    cur.execute("SELECT airport_id, latitude, longitude FROM airport")
    airports = {}
    for airport_id, lat, lon in cur.fetchall():
        airports[airport_id] = (float(lat), float(lon))

    # airlines that are really in the database
    cur.execute("SELECT airline_id FROM airline")
    airline_ids = {row[0] for row in cur.fetchall()}

    total = 0
    skipped_missing_airport = 0
    skipped_same_airport = 0
    skipped_unknown_airport = 0
    skipped_unknown_airline = 0
    skipped_duplicate = 0
    seen = set()
    new_rows = []

    with open(DATA_PATH, encoding="utf-8") as f:
        for row in csv.reader(f):
            total += 1

            # 1) airport ids must be given
            if row[3] == "\\N" or row[5] == "\\N":
                skipped_missing_airport += 1
                continue
            source_id = int(row[3])
            dest_id = int(row[5])

            # 2) departure and arrival must be different
            if source_id == dest_id:
                skipped_same_airport += 1
                continue

            # 3) both airports must exist in the airport table
            if source_id not in airports or dest_id not in airports:
                skipped_unknown_airport += 1
                continue

            # 4) airline: \N -> NULL, unknown id -> skip
            if row[1] == "\\N":
                airline_id = None
            else:
                airline_id = int(row[1])
                if airline_id not in airline_ids:
                    skipped_unknown_airline += 1
                    continue

            # 5) the same route cannot be added twice
            key = (airline_id, source_id, dest_id)
            if key in seen:
                skipped_duplicate += 1
                continue
            seen.add(key)

            codeshare = row[6] == "Y"
            stops = int(row[7]) if row[7].isdigit() else 0

            lat1, lon1 = airports[source_id]
            lat2, lon2 = airports[dest_id]
            distance_km = round(haversine_km(lat1, lon1, lat2, lon2))
            if distance_km > 0:
                est_duration_min = estimate_duration_min(distance_km)
            else:
                distance_km = None
                est_duration_min = None

            new_rows.append((airline_id, source_id, dest_id, codeshare,
                             stops, distance_km, est_duration_min, "active"))

    # insert 1000 rows at a time (much faster than one by one)
    sql = """
        INSERT INTO route (airline_id, source_airport_id, dest_airport_id, codeshare,
                           stops, distance_km, est_duration_min, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    for i in range(0, len(new_rows), 1000):
        cur.executemany(sql, new_rows[i:i + 1000])
    conn.commit()

    print("Rows in routes.dat:", total)
    print("Inserted routes:", len(new_rows))
    print("Skipped - airport id missing (\\N):", skipped_missing_airport)
    print("Skipped - same source and destination:", skipped_same_airport)
    print("Skipped - airport not in airport table:", skipped_unknown_airport)
    print("Skipped - airline not in airline table:", skipped_unknown_airline)
    print("Skipped - duplicate route:", skipped_duplicate)

    cur.close()
    conn.close()


if __name__ == "__main__":
    load_routes() 