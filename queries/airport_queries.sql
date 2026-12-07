-- ============================================================================
-- Parameterized Pure SQL CRUD, Search & Analytics Queries for Airport Module
-- Author: Baris Incekarasulu (Member 3 - Airport Module)
-- Database: MySQL 8 | Driver: mysql-connector-python (%s placeholders)
-- ============================================================================

-- ============================================================================
-- 1. CREATE (Insert Operations)
-- ============================================================================

-- 1.1 Insert a new airport record (All 14 columns)
INSERT INTO airport (
    airport_id, country_id, name, city, iata_code, icao_code,
    latitude, longitude, altitude_ft, timezone, dst,
    tz_timezone, airport_type, data_source
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);


-- ============================================================================
-- 2. READ (Listing, Detail Pages, Search & Web UI Helpers)
-- ============================================================================

-- 2.1 Retrieve paginated list of airports with country name (for Web Table UI)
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
ORDER BY a.name ASC
LIMIT %s OFFSET %s;

-- 2.2 Total airport count (for calculating total pages in Web Pagination)
SELECT COUNT(*) AS total_airports
FROM airport;

-- 2.3 Retrieve a single airport's full details by Primary Key (for Detail Page)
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

-- 2.4 Lookup airport by exact IATA or ICAO code (for Route & Flight Search)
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

-- 2.5 Lightweight autocomplete search for Web Dropdowns (Departure / Arrival)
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
ORDER BY a.name ASC
LIMIT 15;

-- 2.6 Dynamic multi-criteria search & filter (for Web Search Bar)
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
ORDER BY a.name ASC
LIMIT %s OFFSET %s;


-- ============================================================================
-- 3. READ (Analytics & Dashboard Statistics)
-- ============================================================================

-- 3.1 Count airports & calculate average altitude grouped by country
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

-- 3.2 Top 10 highest-altitude airports in the world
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

-- 3.3 Airport distribution by Daylight Saving Time (DST) region
SELECT
    COALESCE(dst, 'Unknown') AS dst_code,
    COUNT(*) AS airport_count
FROM airport
GROUP BY dst_code
ORDER BY airport_count DESC;


-- ============================================================================
-- 4. UPDATE (Modify Operations)
-- ============================================================================

-- 4.1 Full update of an existing airport record (for Admin Edit Form)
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

-- 4.2 Quick update of airport codes and type
UPDATE airport
SET iata_code    = %s,
    icao_code    = %s,
    airport_type = %s
WHERE airport_id = %s;


-- ============================================================================
-- 5. DELETE (Remove Operations)
-- ============================================================================

-- 5.1 Delete an airport record by Primary Key
DELETE FROM airport
WHERE airport_id = %s;