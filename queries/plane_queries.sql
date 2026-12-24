-- Author: Cansu Kurtulan
-- OpenFlights Database Project
-- Aircraft Management SQL Queries


-- 1. READ: List all aircraft
SELECT *
FROM plane
ORDER BY name ASC;


-- 2. READ: Find aircraft by ID
SELECT *
FROM plane
WHERE plane_id = 8;


-- 3. SEARCH: Aircraft name
SELECT *
FROM plane
WHERE name LIKE '%Boeing%';


-- 4. SEARCH: Manufacturer
SELECT *
FROM plane
WHERE manufacturer = 'Airbus';


-- 5. SEARCH: IATA code
SELECT *
FROM plane
WHERE iata_code = '320';


-- 6. SEARCH: ICAO code
SELECT *
FROM plane
WHERE icao_code = 'A320';


-- 7. CRUD demonstration
-- Rollback prevents permanent changes to the dataset.

START TRANSACTION;

-- CREATE
INSERT INTO plane
    (name, manufacturer, iata_code, icao_code)
VALUES
    ('SQL Test Aircraft', 'Test Manufacturer', 'T99', 'T999');

SET @test_plane_id = LAST_INSERT_ID();

-- READ
SELECT *
FROM plane
WHERE plane_id = @test_plane_id;

-- UPDATE
UPDATE plane
SET name = 'SQL Test Aircraft Updated'
WHERE plane_id = @test_plane_id;

-- DELETE
DELETE FROM plane
WHERE plane_id = @test_plane_id;

ROLLBACK;


-- 8. STATISTICS: Dataset summary
SELECT
    COUNT(*) AS total_planes,
    COUNT(DISTINCT manufacturer) AS total_manufacturers,
    COUNT(iata_code) AS with_iata,
    COUNT(icao_code) AS with_icao
FROM plane;


-- 9. ADVANCED QUERY: GROUP BY and HAVING
SELECT
    manufacturer,
    COUNT(*) AS aircraft_count
FROM plane
WHERE manufacturer IS NOT NULL
GROUP BY manufacturer
HAVING COUNT(*) >= 5
ORDER BY aircraft_count DESC;


-- 10. ADVANCED QUERY: INNER JOIN and GROUP BY
-- Requires the route_plane table.

SELECT
    p.plane_id,
    p.name,
    p.manufacturer,
    COUNT(rp.route_id) AS route_count
FROM plane AS p
INNER JOIN route_plane AS rp
    ON p.plane_id = rp.plane_id
GROUP BY p.plane_id, p.name, p.manufacturer
ORDER BY route_count DESC
LIMIT 15;
