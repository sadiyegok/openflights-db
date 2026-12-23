# Havalimanı modülünün ham SQL sorguları (queries/airport_queries.sql ile aynı)

# 1.1 Yeni havalimanı ekler
INSERT_AIRPORT = """
    INSERT INTO airport (
        airport_id, country_id, name, city, iata_code, icao_code,
        latitude, longitude, altitude_ft, timezone, dst,
        tz_timezone, airport_type, data_source
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# 1.2 Sıradaki boş airport_id'yi verir
NEXT_AIRPORT_ID = """
    SELECT COALESCE(MAX(airport_id), 0) + 1 AS next_airport_id
    FROM airport
    FOR UPDATE
"""

# 2.3 Tek havalimanını id ile getirir
GET_AIRPORT = """
    SELECT
        a.airport_id, a.country_id, c.name AS country_name,
        a.name, a.city, a.iata_code, a.icao_code,
        a.latitude, a.longitude, a.altitude_ft, a.timezone, a.dst,
        a.tz_timezone, a.airport_type, a.data_source
    FROM airport a
    LEFT JOIN country c ON a.country_id = c.country_id
    WHERE a.airport_id = %s
"""

# 2.6 İsteğe bağlı filtrelerle arar (NULL = filtre kullanılmaz)
SEARCH_AIRPORTS = """
    SELECT
        a.airport_id, a.name, a.city, c.name AS country_name,
        a.iata_code, a.icao_code, a.latitude, a.longitude,
        a.altitude_ft, a.timezone, a.airport_type
    FROM airport a
    LEFT JOIN country c ON a.country_id = c.country_id
    WHERE (%s IS NULL OR a.name LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR a.city LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR a.country_id = %s)
      AND (%s IS NULL OR a.iata_code = %s)
      AND (%s IS NULL OR a.icao_code = %s)
    ORDER BY a.name ASC, a.airport_id ASC
    LIMIT %s OFFSET %s
"""

# 2.7 2.6 filtrelerine uyan havalimanlarını sayar
COUNT_AIRPORTS = """
    SELECT COUNT(*) AS total_airports
    FROM airport a
    WHERE (%s IS NULL OR a.name LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR a.city LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR a.country_id = %s)
      AND (%s IS NULL OR a.iata_code = %s)
      AND (%s IS NULL OR a.icao_code = %s)
"""

# 2.8 Açılır liste için ülkeleri getirir
LIST_COUNTRIES = """
    SELECT country_id, name
    FROM country
    ORDER BY name ASC
"""

# 2.9 IATA / ICAO kodunu başka havalimanı kullanıyor mu
FIND_CODE_CONFLICTS = """
    SELECT airport_id, name, iata_code, icao_code
    FROM airport
    WHERE (iata_code = %s OR icao_code = %s)
      AND (%s IS NULL OR airport_id <> %s)
"""

# 4.1 Havalimanının tüm alanlarını günceller
UPDATE_AIRPORT = """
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
    WHERE airport_id = %s
"""

# 5.0 Havalimanını kullanan rotaları sayar
COUNT_ROUTES_FOR_AIRPORT = """
    SELECT COUNT(*) AS route_count
    FROM route
    WHERE source_airport_id = %s OR dest_airport_id = %s
"""

# 5.1 Havalimanını siler
DELETE_AIRPORT = """
    DELETE FROM airport
    WHERE airport_id = %s
"""
