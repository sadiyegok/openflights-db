# Havalimanı modülünün ham SQL sorguları (queries/airport_queries.sql ile aynı)

# 2.1 Havalimanlarını sayfa sayfa listeler
LIST_AIRPORTS = """
    SELECT
        a.airport_id, a.name, a.city, c.name AS country_name,
        a.iata_code, a.icao_code, a.latitude, a.longitude,
        a.altitude_ft, a.timezone, a.dst, a.tz_timezone, a.airport_type
    FROM airport a
    LEFT JOIN country c ON a.country_id = c.country_id
    ORDER BY a.name ASC, a.airport_id ASC
    LIMIT %s OFFSET %s
"""

# 2.2 Tüm havalimanlarını sayar
COUNT_ALL_AIRPORTS = """
    SELECT COUNT(*) AS total_airports
    FROM airport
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
