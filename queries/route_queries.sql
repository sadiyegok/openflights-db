-- =========================================
-- CRUD QUERIES FOR THE ROUTE TABLE
-- =========================================

-- READ 1: List all routes with airline and airport names
-- (we use the airport table two times: src = departure, dst = arrival)
SELECT r.route_id,
       al.name  AS airline_name,
       src.name AS source_airport,
       dst.name AS dest_airport,
       r.stops,
       r.distance_km
FROM route r
JOIN airline al  ON r.airline_id = al.airline_id
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id   = dst.airport_id
ORDER BY r.route_id
LIMIT 50;

-- READ 2: Find routes that leave from one airport (example: IST)
SELECT r.route_id, al.name AS airline_name, dst.name AS dest_airport, dst.city
FROM route r
JOIN airline al  ON r.airline_id = al.airline_id
JOIN airport src ON r.source_airport_id = src.airport_id
JOIN airport dst ON r.dest_airport_id   = dst.airport_id
WHERE src.iata_code = 'IST';

-- READ 3: List direct routes (no stops)
SELECT * FROM route WHERE stops = 0;

-- CREATE: Add a new route (route_id is given automatically)
INSERT INTO route (airline_id, source_airport_id, dest_airport_id, codeshare, stops, status)
VALUES (1, 100, 200, FALSE, 0, 'active');

-- UPDATE: Change the number of stops and the status of a route
UPDATE route
SET stops = 1, status = 'suspended'
WHERE route_id = 1;

-- DELETE: Remove a route
DELETE FROM route
WHERE route_id = 1;

-- EXTRA: Count routes leaving each airport (top 10 busiest airports)
SELECT src.name AS airport_name, COUNT(*) AS route_count
FROM route r
JOIN airport src ON r.source_airport_id = src.airport_id
GROUP BY src.name
ORDER BY route_count DESC
LIMIT 10;
