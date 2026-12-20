-- ============================================================================
-- Airport module: CRUD, search and statistics queries
-- Author: Baris Incekarasulu (Member 3 - Airport Module)
-- MySQL 8 | mysql-connector-python (%s placeholders)
-- ============================================================================

-- ============================================================================
-- 1. CREATE
-- ============================================================================

-- 1.1 Add a new airport
INSERT INTO airport (
    airport_id, country_id, name, city, iata_code, icao_code,
    latitude, longitude, altitude_ft, timezone, dst,
    tz_timezone, airport_type, data_source
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);

-- 1.2 Get the next free airport_id
SELECT COALESCE(MAX(airport_id), 0) + 1 AS next_airport_id
FROM airport
FOR UPDATE;


-- ============================================================================
-- 2. READ
-- ============================================================================

-- 2.1 List airports page by page
SELECT
    a.airport_id,
    a.name,
    a.city,
    c.name AS country_name,
    a.iata_code,
    a.icao_code,
    a.latitude,
    a.longitude,
    a.altitude_ft,
    a.timezone,
    a.dst,
    a.tz_timezone,
    a.airport_type
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
ORDER BY a.name ASC, a.airport_id ASC
LIMIT %s OFFSET %s;

-- 2.2 Count all airports
SELECT COUNT(*) AS total_airports
FROM airport;

-- 2.3 Get one airport by id
SELECT
    a.airport_id,
    a.country_id,
    c.name AS country_name,
    a.name,
    a.city,
    a.iata_code,
    a.icao_code,
    a.latitude,
    a.longitude,
    a.altitude_ft,
    a.timezone,
    a.dst,
    a.tz_timezone,
    a.airport_type,
    a.data_source
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
WHERE a.airport_id = %s;

-- 2.4 Find an airport by IATA or ICAO code
SELECT
    a.airport_id,
    a.name,
    a.city,
    c.name AS country_name,
    a.iata_code,
    a.icao_code,
    a.latitude,
    a.longitude,
    a.tz_timezone
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
WHERE a.iata_code = %s OR a.icao_code = %s;

-- 2.5 Autocomplete search by name, city or IATA code
SELECT
    a.airport_id,
    a.name,
    a.city,
    a.iata_code,
    c.name AS country_name
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
WHERE a.iata_code IS NOT NULL
  AND (
      a.name LIKE CONCAT('%', %s, '%')
      OR a.city LIKE CONCAT('%', %s, '%')
      OR a.iata_code LIKE CONCAT(%s, '%')
  )
ORDER BY a.name ASC, a.airport_id ASC
LIMIT 15;

-- 2.6 Search airports with optional filters (NULL = filter not used)
SELECT
    a.airport_id,
    a.name,
    a.city,
    c.name AS country_name,
    a.iata_code,
    a.icao_code,
    a.latitude,
    a.longitude,
    a.altitude_ft,
    a.timezone,
    a.airport_type
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
WHERE (%s IS NULL OR a.name LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.city LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.country_id = %s)
  AND (%s IS NULL OR a.iata_code = %s)
  AND (%s IS NULL OR a.icao_code = %s)
  AND (%s IS NULL OR a.airport_type = %s)
ORDER BY a.name ASC, a.airport_id ASC
LIMIT %s OFFSET %s;

-- 2.7 Count airports matching the 2.6 filters
SELECT COUNT(*) AS total_airports
FROM airport a
WHERE (%s IS NULL OR a.name LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.city LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.country_id = %s)
  AND (%s IS NULL OR a.iata_code = %s)
  AND (%s IS NULL OR a.icao_code = %s)
  AND (%s IS NULL OR a.airport_type = %s);

-- 2.8 List countries for the dropdown
SELECT country_id, name
FROM country
ORDER BY name ASC;

-- 2.9 Check if an IATA / ICAO code is used by another airport
SELECT airport_id, name, iata_code, icao_code
FROM airport
WHERE (iata_code = %s OR icao_code = %s)
  AND (%s IS NULL OR airport_id <> %s);


-- ============================================================================
-- 3. READ (Statistics)
-- ============================================================================

-- 3.1 Airport count and average altitude per country
SELECT
    c.country_id,
    c.name AS country_name,
    COUNT(a.airport_id) AS total_airports,
    ROUND(AVG(a.altitude_ft), 1) AS avg_altitude_ft
FROM airport a
JOIN country c ON a.country_id = c.country_id
GROUP BY c.country_id, c.name
ORDER BY total_airports DESC
LIMIT %s;

-- 3.2 Top 10 highest airports
SELECT
    a.airport_id,
    a.name,
    a.city,
    c.name AS country_name,
    a.iata_code,
    a.altitude_ft
FROM airport a
LEFT JOIN country c ON a.country_id = c.country_id
WHERE a.altitude_ft IS NOT NULL
ORDER BY a.altitude_ft DESC
LIMIT 10;

-- 3.3 Airport count per DST region
SELECT
    COALESCE(dst, 'Unknown') AS dst_code,
    COUNT(*) AS airport_count
FROM airport
GROUP BY dst_code
ORDER BY airport_count DESC;


-- ============================================================================
-- 4. UPDATE
-- ============================================================================

-- 4.1 Update all fields of an airport
UPDATE airport
SET country_id   = %s,
    name         = %s,
    city         = %s,
    iata_code    = %s,
    icao_code    = %s,
    latitude     = %s,
    longitude    = %s,
    altitude_ft  = %s,
    timezone     = %s,
    dst          = %s,
    tz_timezone  = %s,
    airport_type = %s,
    data_source  = %s
WHERE airport_id = %s;

-- 4.2 Update only codes and type
UPDATE airport
SET iata_code    = %s,
    icao_code    = %s,
    airport_type = %s
WHERE airport_id = %s;


-- ============================================================================
-- 5. DELETE
-- ============================================================================

-- 5.0 Count routes that use this airport
SELECT COUNT(*) AS route_count
FROM route
WHERE source_airport_id = %s OR dest_airport_id = %s;

-- 5.1 Delete an airport
DELETE FROM airport
WHERE airport_id = %s;
