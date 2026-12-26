# Parameterized pure SQL queries for Airlines module (MySQL)
# Author: Seyma Bozuntu

FILTER_WHERE = """
WHERE (%s IS NULL OR al.name LIKE CONCAT('%%', %s, '%%'))
  AND (%s IS NULL OR c.name = %s)
  AND (%s IS NULL OR al.iata = %s)
  AND (%s IS NULL OR al.icao = %s)
  AND (%s IS NULL OR al.active = %s)
"""

LIST_AIRLINES = f"""
SELECT
    al.airline_id, al.name, al.alias, al.iata, al.icao,
    al.callsign, al.country_id, c.name AS country, al.active
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
{FILTER_WHERE}
ORDER BY al.name ASC
LIMIT %s OFFSET %s
"""

COUNT_AIRLINES = f"""
SELECT COUNT(*) AS total
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
{FILTER_WHERE}
"""

GET_AIRLINE = """
SELECT
    al.airline_id, al.name, al.alias, al.iata, al.icao,
    al.callsign, al.country_id, c.name AS country, al.active
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
WHERE al.airline_id = %s
"""

LIST_COUNTRIES = """
SELECT country_id, name AS country
FROM country
ORDER BY name ASC
"""

NEXT_AIRLINE_ID = """
SELECT COALESCE(MAX(airline_id), 0) + 1 AS next_id
FROM airlines
"""

INSERT_AIRLINE = """
INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country_id, active)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

UPDATE_AIRLINE = """
UPDATE airlines
SET name = %s,
    alias = %s,
    iata = %s,
    icao = %s,
    callsign = %s,
    country_id = %s,
    active = %s
WHERE airline_id = %s
"""

DELETE_AIRLINE = """
DELETE FROM airlines
WHERE airline_id = %s
"""

STATS_SUMMARY = """
SELECT
    COUNT(*) AS total_airlines,
    SUM(CASE WHEN active = 'Y' THEN 1 ELSE 0 END) AS active_airlines,
    SUM(CASE WHEN active = 'N' THEN 1 ELSE 0 END) AS inactive_airlines,
    COUNT(DISTINCT country_id) AS total_countries
FROM airlines
"""

# Non-trivial query 1: JOIN + GROUP BY + HAVING
STATS_BY_COUNTRY = """
SELECT
    c.name AS country,
    COUNT(*) AS total_airlines,
    SUM(CASE WHEN al.active = 'Y' THEN 1 ELSE 0 END) AS active_airlines,
    SUM(CASE WHEN al.active = 'N' THEN 1 ELSE 0 END) AS inactive_airlines
FROM airlines al
JOIN country c ON al.country_id = c.country_id
GROUP BY c.country_id, c.name
HAVING COUNT(*) >= 5
ORDER BY total_airlines DESC
LIMIT %s
"""

# Non-trivial query 2: JOIN with route and country tables
STATS_TOP_ROUTES = """
SELECT
    al.airline_id,
    al.name,
    al.iata,
    c.name AS country,
    COUNT(r.route_id) AS route_count
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
JOIN route r ON r.airline_id = al.airline_id
GROUP BY al.airline_id, al.name, al.iata, c.name
ORDER BY route_count DESC
LIMIT %s
"""

# Non-trivial query 3: Top departure airports (hubs) for a specific airline (detail page)
AIRLINE_TOP_DEPARTURE_AIRPORTS = """
SELECT
    a.airport_id,
    a.iata_code,
    a.name,
    a.city,
    c.name AS country_name,
    COUNT(r.route_id) AS route_count
FROM route r
JOIN airport a ON r.source_airport_id = a.airport_id
LEFT JOIN country c ON a.country_id = c.country_id
WHERE r.airline_id = %s
GROUP BY a.airport_id, a.iata_code, a.name, a.city, c.name
ORDER BY route_count DESC
LIMIT %s
"""

# Non-trivial query 4: Top airlines by number of distinct destination countries served (4-table JOIN)
STATS_TOP_COUNTRIES_SERVED = """
SELECT
    al.airline_id,
    al.name,
    al.iata,
    COUNT(DISTINCT c.country_id) AS country_count,
    COUNT(r.route_id) AS route_count
FROM airlines al
JOIN route r ON r.airline_id = al.airline_id
JOIN airport a ON r.destination_airport_id = a.airport_id
JOIN country c ON a.country_id = c.country_id
GROUP BY al.airline_id, al.name, al.iata
ORDER BY country_count DESC, route_count DESC
LIMIT %s
"""