-- =========================================
-- CRUD QUERIES FOR THE ROUTE TABLE
-- Database: MySQL 8 | Driver: mysql-connector-python
-- %s = a value that comes from Python (safe against SQL injection)
-- =========================================


-- =========================================
-- READ
-- =========================================

-- READ 1: Search and list routes (one page)
-- Every filter is optional: if the value is NULL, that filter is not used.
-- LEFT JOIN airline: routes without an airline are still shown.
-- The airport table is used two times: src = departure, dst = arrival.
-- Parameters: source IATA (x2), destination IATA (x2), airline_id (x2),
--             stops (x2), status (x2), page size, offset
SELECT r.route_id,
       al.name       AS airline_name,
       src.iata_code AS source_iata,
       src.city      AS source_city,
       dst.iata_code AS dest_iata,
       dst.city      AS dest_city,
       r.codeshare,
       r.stops,
       r.distance_km,
       r.est_duration_min,
       r.status
FROM route r
LEFT JOIN airline al ON r.airline_id = al.airline_id
JOIN airport src     ON r.source_airport_id = src.airport_id
JOIN airport dst     ON r.dest_airport_id   = dst.airport_id
WHERE (%s IS NULL OR src.iata_code = %s)
  AND (%s IS NULL OR dst.iata_code = %s)
  AND (%s IS NULL OR r.airline_id = %s)
  AND (%s IS NULL OR r.stops = %s)
  AND (%s IS NULL OR r.status = %s)
ORDER BY r.route_id
LIMIT %s OFFSET %s;

-- READ 2: How many routes match the same filters (for page numbers)
SELECT COUNT(*) AS total_routes
FROM route r
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id   = dst.airport_id
WHERE (%s IS NULL OR src.iata_code = %s)
  AND (%s IS NULL OR dst.iata_code = %s)
  AND (%s IS NULL OR r.airline_id = %s)
  AND (%s IS NULL OR r.stops = %s)
  AND (%s IS NULL OR r.status = %s);

-- READ 3: One route with all details (detail page and edit form)
SELECT r.route_id,
       r.airline_id,
       al.name       AS airline_name,
       r.source_airport_id,
       src.name      AS source_airport,
       src.iata_code AS source_iata,
       src.city      AS source_city,
       r.dest_airport_id,
       dst.name      AS dest_airport,
       dst.iata_code AS dest_iata,
       dst.city      AS dest_city,
       r.codeshare,
       r.stops,
       r.distance_km,
       r.est_duration_min,
       r.status
FROM route r
LEFT JOIN airline al ON r.airline_id = al.airline_id
JOIN airport src     ON r.source_airport_id = src.airport_id
JOIN airport dst     ON r.dest_airport_id   = dst.airport_id
WHERE r.route_id = %s;

-- READ 4: Coordinates of the two airports (Python calculates distance_km from these)
SELECT airport_id, latitude, longitude
FROM airport
WHERE airport_id IN (%s, %s);


-- =========================================
-- CREATE
-- =========================================

-- CHECK before CREATE / UPDATE: does the same route already exist?
-- <=> is "NULL-safe equal": NULL <=> NULL is TRUE (normal = gives NULL)
-- Last parameter: the route_id that is being edited (use 0 when adding a new route)
SELECT COUNT(*) AS same_routes
FROM route
WHERE airline_id <=> %s
  AND source_airport_id = %s
  AND dest_airport_id   = %s
  AND route_id <> %s;

-- CREATE: Add a new route (route_id is given automatically)
INSERT INTO route (airline_id, source_airport_id, dest_airport_id, codeshare,
                   stops, distance_km, est_duration_min, status)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s);


-- =========================================
-- UPDATE
-- =========================================

-- UPDATE: Change all fields of a route
UPDATE route
SET airline_id        = %s,
    source_airport_id = %s,
    dest_airport_id   = %s,
    codeshare         = %s,
    stops             = %s,
    distance_km       = %s,
    est_duration_min  = %s,
    status            = %s
WHERE route_id = %s;

-- UPDATE (quick): Change only the status of a route
UPDATE route
SET status = %s
WHERE route_id = %s;


-- =========================================
-- DELETE
-- =========================================

-- DELETE: Remove a route
-- (its rows in route_plane are deleted automatically: ON DELETE CASCADE)
DELETE FROM route
WHERE route_id = %s;


-- =========================================
-- EXTRA: STATISTICS
-- =========================================

-- STAT 1: Top 10 busiest airports (most departing routes)
SELECT src.airport_id, src.name AS airport_name, src.iata_code, src.city,
       COUNT(*) AS route_count
FROM route r
JOIN airport src ON r.source_airport_id = src.airport_id
GROUP BY src.airport_id, src.name, src.iata_code, src.city
ORDER BY route_count DESC
LIMIT 10;

-- STAT 2: Top 10 airlines with the most routes
SELECT al.airline_id, al.name AS airline_name, COUNT(*) AS route_count
FROM route r
JOIN airline al ON r.airline_id = al.airline_id
GROUP BY al.airline_id, al.name
ORDER BY route_count DESC
LIMIT 10;

-- STAT 3: Top 10 longest routes
SELECT r.route_id, al.name AS airline_name,
       src.iata_code AS source_iata, src.city AS source_city,
       dst.iata_code AS dest_iata,  dst.city AS dest_city,
       r.distance_km, r.est_duration_min
FROM route r
LEFT JOIN airline al ON r.airline_id = al.airline_id
JOIN airport src     ON r.source_airport_id = src.airport_id
JOIN airport dst     ON r.dest_airport_id   = dst.airport_id
WHERE r.distance_km IS NOT NULL
ORDER BY r.distance_km DESC
LIMIT 10;


-- =========================================
-- EXTRA: ONE-STOP CONNECTIONS (self-join)
-- "How can I fly from A to B with one change?"
-- r1 = first flight (A -> X), r2 = second flight (X -> B)
-- Parameters: A's IATA, B's IATA
-- =========================================
SELECT mid.iata_code AS via_iata,
       mid.name      AS via_airport,
       mid.city      AS via_city,
       MIN(r1.distance_km + r2.distance_km) AS total_km
FROM route r1
JOIN route r2    ON r1.dest_airport_id = r2.source_airport_id
JOIN airport a   ON r1.source_airport_id = a.airport_id
JOIN airport mid ON r1.dest_airport_id   = mid.airport_id
JOIN airport b   ON r2.dest_airport_id   = b.airport_id
WHERE a.iata_code = %s
  AND b.iata_code = %s
GROUP BY mid.airport_id, mid.iata_code, mid.name, mid.city
ORDER BY total_km
LIMIT 10;