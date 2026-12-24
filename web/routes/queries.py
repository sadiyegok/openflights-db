# Author: Sadiye Gök
# Raw SQL queries of the routes module (same as queries/route_queries.sql)
# Every value from the user is sent with %s (parameterized -> no SQL injection)

# Filters of the list page. Each filter is optional: if the value is NULL, it is not used.
# Parameters: source IATA (x2), destination IATA (x2), airline_id (x2), stops (x2), status (x2)
_FILTERS = """
    WHERE (%s IS NULL OR src.iata_code = %s)
      AND (%s IS NULL OR dst.iata_code = %s)
      AND (%s IS NULL OR r.airline_id = %s)
      AND (%s IS NULL OR r.stops = %s)
      AND (%s IS NULL OR r.status = %s)
"""

# READ 1: one page of routes (LEFT JOIN: routes without an airline are shown too)
LIST_ROUTES = """
    SELECT r.route_id,
           al.name       AS airline_name,
           src.iata_code AS source_iata,
           src.city      AS source_city,
           dst.iata_code AS dest_iata,
           dst.city      AS dest_city,
           r.codeshare, r.stops, r.distance_km, r.est_duration_min, r.status
    FROM route r
    LEFT JOIN airlines al ON r.airline_id = al.airline_id
    JOIN airport src      ON r.source_airport_id = src.airport_id
    JOIN airport dst      ON r.dest_airport_id   = dst.airport_id
""" + _FILTERS + """
    ORDER BY r.route_id
    LIMIT %s OFFSET %s
"""

# READ 2: number of routes with the same filters (for page numbers)
COUNT_ROUTES = """
    SELECT COUNT(*) AS total
    FROM route r
    JOIN airport src ON r.source_airport_id = src.airport_id
    JOIN airport dst ON r.dest_airport_id   = dst.airport_id
""" + _FILTERS

# READ 3: one route with all details
GET_ROUTE = """
    SELECT r.route_id, r.airline_id, al.name AS airline_name,
           r.source_airport_id, src.name AS source_airport,
           src.iata_code AS source_iata, src.city AS source_city,
           r.dest_airport_id, dst.name AS dest_airport,
           dst.iata_code AS dest_iata, dst.city AS dest_city,
           r.codeshare, r.stops, r.distance_km, r.est_duration_min, r.status, r.notes
    FROM route r
    LEFT JOIN airlines al ON r.airline_id = al.airline_id
    JOIN airport src      ON r.source_airport_id = src.airport_id
    JOIN airport dst      ON r.dest_airport_id   = dst.airport_id
    WHERE r.route_id = %s
"""

# Airlines that have routes (dropdown of the search form)
AIRLINES_WITH_ROUTES = """
    SELECT DISTINCT al.airline_id, al.name
    FROM airlines al
    JOIN route r ON r.airline_id = al.airline_id
    ORDER BY al.name
"""

# Active airlines + the airline of the route being edited (dropdown of the form)
# Parameter: current airline_id (or NULL for a new route)
AIRLINES_FOR_FORM = """
    SELECT airline_id, name
    FROM airlines
    WHERE active = 'Y' OR airline_id = %s
    ORDER BY name
"""

# Airport by IATA code (the form uses codes; the route table uses ids)
GET_AIRPORT_BY_IATA = """
    SELECT airport_id, name, city, latitude, longitude
    FROM airport
    WHERE iata_code = %s
"""

# Does the airline exist? (the form value could be changed by hand)
AIRLINE_EXISTS = """
    SELECT COUNT(*) AS n FROM airlines WHERE airline_id = %s
"""

# Is the same route already there? <=> is NULL-safe equal (NULL <=> NULL is TRUE)
# Last parameter: route_id being edited (0 for a new route)
SAME_ROUTE_COUNT = """
    SELECT COUNT(*) AS n
    FROM route
    WHERE airline_id <=> %s
      AND source_airport_id = %s
      AND dest_airport_id   = %s
      AND route_id <> %s
"""

# CREATE
INSERT_ROUTE = """
    INSERT INTO route (airline_id, source_airport_id, dest_airport_id, codeshare,
                       stops, distance_km, est_duration_min, status, notes)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# UPDATE
UPDATE_ROUTE = """
    UPDATE route
    SET airline_id = %s, source_airport_id = %s, dest_airport_id = %s, codeshare = %s,
        stops = %s, distance_km = %s, est_duration_min = %s, status = %s, notes = %s
    WHERE route_id = %s
"""

# DELETE (its route_plane rows are deleted too: ON DELETE CASCADE)
DELETE_ROUTE = """
    DELETE FROM route WHERE route_id = %s
"""



# ---------- EXTRA: statistics page ----------

# Top 10 busiest airports (most departing routes)
BUSIEST_AIRPORTS = """
    SELECT src.airport_id, src.name, src.iata_code, src.city,
           COUNT(*) AS route_count
    FROM route r
    JOIN airport src ON r.source_airport_id = src.airport_id
    GROUP BY src.airport_id, src.name, src.iata_code, src.city
    ORDER BY route_count DESC
    LIMIT 10
"""

# Number of direct routes from A to B
# Parameters: A's IATA, B's IATA
DIRECT_ROUTE_COUNT = """
    SELECT COUNT(*) AS n
    FROM route r
    JOIN airport a ON r.source_airport_id = a.airport_id
    JOIN airport b ON r.dest_airport_id   = b.airport_id
    WHERE a.iata_code = %s AND b.iata_code = %s
"""

# One-stop connections (SELF-JOIN: the route table is used two times)
# r1 = first flight (A -> X), r2 = second flight (X -> B)
# Parameters: A's IATA, B's IATA
ONE_STOP_CONNECTIONS = """
    SELECT mid.iata_code AS via_iata,
           mid.name      AS via_airport,
           mid.city      AS via_city,
           MIN(r1.distance_km + r2.distance_km) AS total_km,
           COUNT(*) AS options
    FROM route r1
    JOIN route r2    ON r1.dest_airport_id = r2.source_airport_id
    JOIN airport a   ON r1.source_airport_id = a.airport_id
    JOIN airport mid ON r1.dest_airport_id   = mid.airport_id
    JOIN airport b   ON r2.dest_airport_id   = b.airport_id
    WHERE a.iata_code = %s
      AND b.iata_code = %s
    GROUP BY mid.airport_id, mid.iata_code, mid.name, mid.city
    ORDER BY total_km
    LIMIT 10
"""


# Planes used on one route (route_plane links route and plane)
PLANES_OF_ROUTE = """
    SELECT p.plane_id, p.name, p.iata_code
    FROM route_plane rp
    JOIN plane p ON rp.plane_id = p.plane_id
    WHERE rp.route_id = %s
    ORDER BY p.name
"""