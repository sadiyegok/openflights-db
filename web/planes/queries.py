# Author: Cansu Kurtulan
# SQL queries for aircraft management.

FILTER_CONDITIONS = """
    WHERE (%s IS NULL OR name LIKE CONCAT('%%', %s, '%%'))
      AND (%s IS NULL OR manufacturer LIKE CONCAT('%%', %s, '%%'))
      AND (%s IS NULL OR iata_code = %s)
      AND (%s IS NULL OR icao_code = %s)
"""

# READ and SEARCH
LIST_PLANES = """
    SELECT plane_id, name, manufacturer, iata_code, icao_code
    FROM plane
""" + FILTER_CONDITIONS + """
    ORDER BY name ASC, plane_id ASC
    LIMIT %s OFFSET %s
"""

COUNT_PLANES = """
    SELECT COUNT(*) AS total
    FROM plane
""" + FILTER_CONDITIONS

GET_PLANE = """
    SELECT plane_id, name, manufacturer, iata_code, icao_code
    FROM plane
    WHERE plane_id = %s
"""

LIST_MANUFACTURERS = """
    SELECT DISTINCT manufacturer
    FROM plane
    WHERE manufacturer IS NOT NULL
    ORDER BY manufacturer ASC
"""

# CREATE
INSERT_PLANE = """
    INSERT INTO plane
        (name, manufacturer, iata_code, icao_code)
    VALUES (%s, %s, %s, %s)
"""

# UPDATE
UPDATE_PLANE = """
    UPDATE plane
    SET name = %s,
        manufacturer = %s,
        iata_code = %s,
        icao_code = %s
    WHERE plane_id = %s
"""

# DELETE
DELETE_PLANE = """
    DELETE FROM plane
    WHERE plane_id = %s
"""

# General statistics
STATS_SUMMARY = """
    SELECT
        COUNT(*) AS total_planes,
        COUNT(DISTINCT manufacturer) AS total_manufacturers,
        COUNT(iata_code) AS with_iata,
        COUNT(icao_code) AS with_icao
    FROM plane
"""

# Advanced query: GROUP BY and HAVING
STATS_BY_MANUFACTURER = """
    SELECT manufacturer, COUNT(*) AS aircraft_count
    FROM plane
    WHERE manufacturer IS NOT NULL
    GROUP BY manufacturer
    HAVING COUNT(*) >= %s
    ORDER BY aircraft_count DESC, manufacturer ASC
"""

# Advanced query: JOIN and GROUP BY
STATS_TOP_ROUTES = """
    SELECT
        p.plane_id,
        p.name,
        p.manufacturer,
        COUNT(rp.route_id) AS route_count
    FROM plane AS p
    INNER JOIN route_plane AS rp
        ON p.plane_id = rp.plane_id
    GROUP BY p.plane_id, p.name, p.manufacturer
    ORDER BY route_count DESC, p.plane_id ASC
    LIMIT %s
"""
