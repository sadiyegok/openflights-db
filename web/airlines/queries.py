# Parameterized pure SQL queries for Airlines module (MySQL)
# Author: Seyma Bozuntu

FILTER_WHERE = """
WHERE (%s IS NULL OR name LIKE CONCAT('%%', %s, '%%'))
  AND (%s IS NULL OR country = %s)
  AND (%s IS NULL OR iata = %s)
  AND (%s IS NULL OR icao = %s)
  AND (%s IS NULL OR active = %s)
"""

LIST_AIRLINES = f"""
SELECT airline_id, name, alias, iata, icao, callsign, country, active
FROM airlines
{FILTER_WHERE}
ORDER BY name ASC
LIMIT %s OFFSET %s
"""

COUNT_AIRLINES = f"""
SELECT COUNT(*) AS total
FROM airlines
{FILTER_WHERE}
"""

GET_AIRLINE = """
SELECT airline_id, name, alias, iata, icao, callsign, country, active
FROM airlines
WHERE airline_id = %s
"""

LIST_COUNTRIES = """
SELECT DISTINCT country
FROM airlines
WHERE country IS NOT NULL AND TRIM(country) <> ''
ORDER BY country ASC
"""

NEXT_AIRLINE_ID = """
SELECT COALESCE(MAX(airline_id), 0) + 1 AS next_id
FROM airlines
"""

INSERT_AIRLINE = """
INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country, active)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

UPDATE_AIRLINE = """
UPDATE airlines
SET name = %s,
    alias = %s,
    iata = %s,
    icao = %s,
    callsign = %s,
    country = %s,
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
    COUNT(DISTINCT country) AS total_countries
FROM airlines
"""

# Non-trivial query 1: GROUP BY + HAVING
STATS_BY_COUNTRY = """
SELECT
    country,
    COUNT(*) AS total_airlines,
    SUM(CASE WHEN active = 'Y' THEN 1 ELSE 0 END) AS active_airlines,
    SUM(CASE WHEN active = 'N' THEN 1 ELSE 0 END) AS inactive_airlines
FROM airlines
WHERE country IS NOT NULL AND TRIM(country) <> ''
GROUP BY country
HAVING COUNT(*) >= 5
ORDER BY total_airlines DESC
LIMIT %s
"""

# Non-trivial query 2: JOIN with route table (used when route table exists)
STATS_TOP_ROUTES = """
SELECT
    al.airline_id,
    al.name,
    al.iata,
    al.country,
    COUNT(r.route_id) AS route_count
FROM airlines al
JOIN route r ON r.airline_id = al.airline_id
GROUP BY al.airline_id, al.name, al.iata, al.country
ORDER BY route_count DESC
LIMIT %s
"""