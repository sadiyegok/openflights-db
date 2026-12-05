-- ============================================================================
-- Parameterized Pure SQL CRUD & Search Queries for Airlines Module (MySQL)
-- Author: Seyma Bozuntu (Member 2)
-- Security: Uses %s placeholders for safe execution via mysql-connector-python
-- ============================================================================

-- 1. CREATE: Insert a new airline record
INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country, active)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s);

-- 2. READ: Retrieve all airlines ordered by name (paginated)
SELECT airline_id, name, alias, iata, icao, callsign, country, active
FROM airlines
ORDER BY name ASC
LIMIT %s OFFSET %s;

-- 3. READ: Retrieve a single airline by primary key (airline_id)
SELECT airline_id, name, alias, iata, icao, callsign, country, active
FROM airlines
WHERE airline_id = %s;

-- 4. READ (Search & Filter): Dynamic search by name, country, IATA, ICAO, or status
SELECT airline_id, name, alias, iata, icao, callsign, country, active
FROM airlines
WHERE (%s IS NULL OR name LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR country = %s)
  AND (%s IS NULL OR iata = %s)
  AND (%s IS NULL OR icao = %s)
  AND (%s IS NULL OR active = %s)
ORDER BY name ASC;

-- 5. READ (Analytics): Count active vs. inactive airlines grouped by country
SELECT country, active, COUNT(*) AS total_airlines
FROM airlines
WHERE country IS NOT NULL
GROUP BY country, active
ORDER BY total_airlines DESC
LIMIT %s;

-- 6. UPDATE: Update an existing airline's details
UPDATE airlines
SET name = %s,
    alias = %s,
    iata = %s,
    icao = %s,
    callsign = %s,
    country = %s,
    active = %s
WHERE airline_id = %s;

-- 7. UPDATE (Status Toggle): Activate or deactivate an airline
UPDATE airlines
SET active = %s
WHERE airline_id = %s;

-- 8. DELETE: Remove an airline record by primary key
DELETE FROM airlines
WHERE airline_id = %s;