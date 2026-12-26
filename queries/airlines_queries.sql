-- ============================================================================
-- Parameterized Pure SQL CRUD & Analytics Queries for Airlines Module (MySQL)
-- Author: Seyma Bozuntu (Member 2)
-- Security: Uses %s placeholders for safe execution via mysql-connector-python
-- ============================================================================

-- 1. CREATE: Insert a new airline record
INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country_id, active)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s);

-- 2. READ: Retrieve all airlines ordered by name (paginated, with country name)
SELECT
    al.airline_id, al.name, al.alias, al.iata, al.icao,
    al.callsign, al.country_id, c.name AS country, al.active
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
ORDER BY al.name ASC
LIMIT %s OFFSET %s;

-- 3. READ: Retrieve a single airline by primary key (airline_id)
SELECT
    al.airline_id, al.name, al.alias, al.iata, al.icao,
    al.callsign, al.country_id, c.name AS country, al.active
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
WHERE al.airline_id = %s;

-- 4. READ (Search & Filter): Dynamic search by name, country, IATA, ICAO, or status
SELECT
    al.airline_id, al.name, al.alias, al.iata, al.icao,
    al.callsign, al.country_id, c.name AS country, al.active
FROM airlines al
LEFT JOIN country c ON al.country_id = c.country_id
WHERE (%s IS NULL OR al.name LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR c.name = %s)
  AND (%s IS NULL OR al.iata = %s)
  AND (%s IS NULL OR al.icao = %s)
  AND (%s IS NULL OR al.active = %s)
ORDER BY al.name ASC
LIMIT %s OFFSET %s;

-- 5. UPDATE: Update an existing airline's details
UPDATE airlines
SET name = %s,
    alias = %s,
    iata = %s,
    icao = %s,
    callsign = %s,
    country_id = %s,
    active = %s
WHERE airline_id = %s;

-- 6. DELETE: Remove an airline record by primary key
DELETE FROM airlines
WHERE airline_id = %s;

-- 7. ANALYTICS (Non-trivial 1): Top countries with at least 5 airlines (JOIN + GROUP BY + HAVING)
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
LIMIT %s;

-- 8. ANALYTICS (Non-trivial 2): Top airlines by total route count (3-table JOIN)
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
LIMIT %s;

-- 9. ANALYTICS (Non-trivial 3): Top departure airports (hubs) for a specific airline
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
LIMIT %s;

-- 10. ANALYTICS (Non-trivial 4): Top airlines by distinct destination countries served (4-table JOIN)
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
LIMIT %s;