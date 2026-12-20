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