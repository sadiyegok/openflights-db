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
ORDER BY a.name ASC, a.airport_id ASC
LIMIT %s OFFSET %s;

-- 2.7 Count airports matching the 2.6 filters
SELECT COUNT(*) AS total_airports
FROM airport a
WHERE (%s IS NULL OR a.name LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.city LIKE CONCAT('%', %s, '%'))
  AND (%s IS NULL OR a.country_id = %s)
  AND (%s IS NULL OR a.iata_code = %s)
  AND (%s IS NULL OR a.icao_code = %s);

-- 2.8 List countries for the dropdown
SELECT country_id, name
FROM country
ORDER BY name ASC;

-- 2.9 Check if an IATA / ICAO code is used by another airport
SELECT airport_id, name, iata_code, icao_code
FROM airport
WHERE (iata_code = %s OR icao_code = %s)
  AND (%s IS NULL OR airport_id <> %s);

-- 2.10 Count departing routes of an airport (total, domestic, international)
SELECT
    COUNT(*) AS total_routes,
    COALESCE(SUM(src.country_id = dst.country_id), 0) AS domestic_routes,
    COALESCE(SUM(src.country_id <> dst.country_id), 0) AS international_routes
FROM route r
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id = dst.airport_id
WHERE r.source_airport_id = %s;

-- 2.11 List direct destinations of an airport
SELECT
    dst.airport_id, dst.name, dst.city, dst.iata_code,
    c.name AS country_name,
    COUNT(DISTINCT r.airline_id) AS airline_count,
    MIN(r.distance_km) AS distance_km
FROM route r
JOIN airport dst ON r.dest_airport_id = dst.airport_id
LEFT JOIN country c ON dst.country_id = c.country_id
WHERE r.source_airport_id = %s
GROUP BY dst.airport_id, dst.name, dst.city, dst.iata_code, c.name
ORDER BY airline_count DESC, dst.name ASC;

-- 2.12 List airlines departing from an airport
SELECT
    al.airline_id, al.name, c.name AS country,
    COUNT(*) AS route_count
FROM route r
JOIN airlines al ON r.airline_id = al.airline_id
LEFT JOIN country c ON al.country_id = c.country_id
WHERE r.source_airport_id = %s
GROUP BY al.airline_id, al.name, c.name
ORDER BY route_count DESC, al.name ASC;

-- 2.13 List planes used on routes departing from an airport
SELECT
    p.plane_id, p.name, p.manufacturer, p.iata_code,
    COUNT(*) AS route_count
FROM route r
JOIN route_plane rp ON rp.route_id = r.route_id
JOIN plane p ON rp.plane_id = p.plane_id
WHERE r.source_airport_id = %s
GROUP BY p.plane_id, p.name, p.manufacturer, p.iata_code
ORDER BY route_count DESC, p.name ASC, p.plane_id ASC;


-- ============================================================================
-- 3. READ (Statistics)
-- ============================================================================

-- 3.1 Count airports that have no routes
SELECT
    (SELECT COUNT(*) FROM airport) AS total_airports,
    COUNT(*) AS no_route_airports
FROM airport a
WHERE NOT EXISTS (SELECT 1 FROM route r WHERE r.source_airport_id = a.airport_id)
  AND NOT EXISTS (SELECT 1 FROM route r WHERE r.dest_airport_id = a.airport_id);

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
ORDER BY a.altitude_ft DESC, a.name ASC
LIMIT 10;

-- 3.3 Airport count per DST region
SELECT
    COALESCE(dst, 'Not set') AS dst_code,
    COUNT(*) AS airport_count
FROM airport
GROUP BY dst_code
ORDER BY airport_count DESC;

-- 3.4 Airport with the most departing routes in each country
WITH airport_routes AS (
    -- 1) Count departing routes of each airport
    SELECT
        a.airport_id, a.country_id, a.name, a.city, a.iata_code,
        COUNT(*) AS route_count
    FROM route r
    JOIN airport a ON r.source_airport_id = a.airport_id
    GROUP BY a.airport_id, a.country_id, a.name, a.city, a.iata_code
),
ranked AS (
    -- 2) Rank airports inside their own country
    SELECT
        ar.*,
        ROW_NUMBER() OVER (
            PARTITION BY ar.country_id
            ORDER BY ar.route_count DESC, ar.name ASC
        ) AS rank_in_country
    FROM airport_routes ar
)
-- 3) Keep the first airport of each country
SELECT
    c.country_id, c.name AS country_name,
    ra.airport_id, ra.name, ra.city, ra.iata_code, ra.route_count
FROM ranked ra
JOIN country c ON ra.country_id = c.country_id
WHERE ra.rank_in_country = 1
ORDER BY ra.route_count DESC, c.name ASC
LIMIT %s;

-- 3.5 Top 10 airports by number of foreign countries reached
SELECT
    src.airport_id, src.name, src.iata_code, c.name AS country_name,
    COUNT(DISTINCT dst.country_id) AS country_count
FROM route r
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id = dst.airport_id
LEFT JOIN country c ON src.country_id = c.country_id
WHERE dst.country_id <> src.country_id
GROUP BY src.airport_id, src.name, src.iata_code, c.name
ORDER BY country_count DESC, src.name ASC
LIMIT 10;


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

-- 4.3 Recalculate the distance of the airport's routes (Haversine, km)
UPDATE route r
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id = dst.airport_id
SET r.distance_km = NULLIF(ROUND(2 * 6371 * ASIN(SQRT(
        POWER(SIN(RADIANS(dst.latitude - src.latitude) / 2), 2)
        + COS(RADIANS(src.latitude)) * COS(RADIANS(dst.latitude))
        * POWER(SIN(RADIANS(dst.longitude - src.longitude) / 2), 2)
    ))), 0)
WHERE r.source_airport_id = %s OR r.dest_airport_id = %s;

-- 4.4 Recalculate the duration of the same routes (800 km/h + 30 minutes)
UPDATE route
SET est_duration_min = ROUND(distance_km / 800e0 * 60) + 30
WHERE source_airport_id = %s OR dest_airport_id = %s;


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
