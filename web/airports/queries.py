# Author: Barış İncekarasulu
# Havalimanı modülünün ham SQL sorguları (queries/airport_queries.sql ile aynı)

# 1.1 Yeni havalimanı ekler
INSERT_AIRPORT = """
    INSERT INTO airport (
        airport_id, country_id, name, city, iata_code, icao_code,
        latitude, longitude, altitude_ft, time_zone_id, dst,
        airport_type, data_source
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# 1.2 Sıradaki boş airport_id'yi verir
NEXT_AIRPORT_ID = """
    SELECT COALESCE(MAX(airport_id), 0) + 1 AS next_airport_id
    FROM airport
    FOR UPDATE
"""

# 1.3 Saat dilimini ekler
INSERT_TIME_ZONE = """
    INSERT INTO time_zone (tz_name, utc_offset)
    VALUES (%s, %s)
"""

# 2.0 Saat dilimini ad ve farka göre bulur
FIND_TIME_ZONE = """
    SELECT time_zone_id
    FROM time_zone
    WHERE tz_name <=> %s AND utc_offset <=> CAST(%s AS DECIMAL(4, 2))
"""

# 2.3 Tek havalimanını id ile getirir
GET_AIRPORT = """
    SELECT
        a.airport_id, a.country_id, c.name AS country_name,
        a.name, a.city, a.iata_code, a.icao_code,
        a.latitude, a.longitude, a.altitude_ft, tz.utc_offset AS timezone, a.dst,
        tz.tz_name AS tz_timezone, a.airport_type, a.data_source
    FROM airport a
    LEFT JOIN country c ON a.country_id = c.country_id
    LEFT JOIN time_zone tz ON a.time_zone_id = tz.time_zone_id
    WHERE a.airport_id = %s
"""

# 2.6 İsteğe bağlı filtrelerle arar (NULL = filtre kullanılmaz)
SEARCH_AIRPORTS = """
    SELECT
        a.airport_id, a.name, a.city, c.name AS country_name,
        a.iata_code, a.icao_code, a.latitude, a.longitude,
        a.altitude_ft, a.airport_type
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

# 2.10 Havalimanından kalkan rotaları sayar (toplam, iç hat, dış hat)
COUNT_DEPARTURES = """
    SELECT
        COUNT(*) AS total_routes,
        COALESCE(SUM(src.country_id = dst.country_id), 0) AS domestic_routes,
        COALESCE(SUM(src.country_id <> dst.country_id), 0) AS international_routes
    FROM route r
    JOIN airport src ON r.source_airport_id = src.airport_id
    JOIN airport dst ON r.dest_airport_id = dst.airport_id
    WHERE r.source_airport_id = %s
"""

# 2.11 Havalimanından doğrudan gidilen yerleri getirir
LIST_DESTINATIONS = """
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
    ORDER BY airline_count DESC, dst.name ASC
"""

# 2.12 Havalimanından kalkan havayollarını getirir
LIST_AIRLINES = """
    SELECT
        al.airline_id, al.name, c.name AS country,
        COUNT(*) AS route_count
    FROM route r
    JOIN airlines al ON r.airline_id = al.airline_id
    LEFT JOIN country c ON al.country_id = c.country_id
    WHERE r.source_airport_id = %s
    GROUP BY al.airline_id, al.name, c.name
    ORDER BY route_count DESC, al.name ASC
"""

# 2.13 Havalimanından kalkan rotalarda kullanılan uçakları getirir
LIST_PLANES = """
    SELECT
        p.plane_id, p.name, p.manufacturer, p.iata_code,
        COUNT(*) AS route_count
    FROM route r
    JOIN route_plane rp ON rp.route_id = r.route_id
    JOIN plane p ON rp.plane_id = p.plane_id
    WHERE r.source_airport_id = %s
    GROUP BY p.plane_id, p.name, p.manufacturer, p.iata_code
    ORDER BY route_count DESC, p.name ASC, p.plane_id ASC
"""

# 3.1 Hiç rotası olmayan havalimanlarını sayar
STATS_NO_ROUTES = """
    SELECT
        (SELECT COUNT(*) FROM airport) AS total_airports,
        COUNT(*) AS no_route_airports
    FROM airport a
    WHERE NOT EXISTS (SELECT 1 FROM route r WHERE r.source_airport_id = a.airport_id)
      AND NOT EXISTS (SELECT 1 FROM route r WHERE r.dest_airport_id = a.airport_id)
"""

# 3.2 En yüksek 10 havalimanı
STATS_HIGHEST = """
    SELECT
        a.airport_id, a.name, a.city, c.name AS country_name,
        a.iata_code, a.altitude_ft
    FROM airport a
    LEFT JOIN country c ON a.country_id = c.country_id
    WHERE a.altitude_ft IS NOT NULL
    ORDER BY a.altitude_ft DESC, a.name ASC
    LIMIT 10
"""

# 3.3 DST bölgelerine göre havalimanı sayısı
STATS_BY_DST = """
    SELECT
        COALESCE(dst, 'Not set') AS dst_code,
        COUNT(*) AS airport_count
    FROM airport
    GROUP BY dst_code
    ORDER BY airport_count DESC
"""

# 3.4 Her ülkenin en çok kalkış rotası olan havalimanı
STATS_BUSIEST_BY_COUNTRY = """
    WITH airport_routes AS (
        -- 1) Her havalimanından kalkan rotaları sayar
        SELECT
            a.airport_id, a.country_id, a.name, a.city, a.iata_code,
            COUNT(*) AS route_count
        FROM route r
        JOIN airport a ON r.source_airport_id = a.airport_id
        GROUP BY a.airport_id, a.country_id, a.name, a.city, a.iata_code
    ),
    ranked AS (
        -- 2) Havalimanlarını kendi ülkesi içinde sıralar
        SELECT
            ar.*,
            ROW_NUMBER() OVER (
                PARTITION BY ar.country_id
                ORDER BY ar.route_count DESC, ar.name ASC
            ) AS rank_in_country
        FROM airport_routes ar
    )
    -- 3) Her ülkenin birincisini seçer
    SELECT
        c.country_id, c.name AS country_name,
        ra.airport_id, ra.name, ra.city, ra.iata_code, ra.route_count
    FROM ranked ra
    JOIN country c ON ra.country_id = c.country_id
    WHERE ra.rank_in_country = 1
    ORDER BY ra.route_count DESC, c.name ASC
    LIMIT %s
"""

# 3.5 En çok yabancı ülkeye uçulan 10 havalimanı
STATS_MOST_COUNTRIES = """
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
    LIMIT 10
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
        time_zone_id = %s,
        dst          = %s,
        airport_type = %s,
        data_source  = %s
    WHERE airport_id = %s
"""

# 4.3 Havalimanının rotalarındaki mesafeyi yeniden hesaplar (Haversine, km)
UPDATE_ROUTE_DISTANCES = """
    UPDATE route r
    JOIN airport src ON r.source_airport_id = src.airport_id
    JOIN airport dst ON r.dest_airport_id = dst.airport_id
    SET r.distance_km = NULLIF(ROUND(2 * 6371 * ASIN(SQRT(
            POWER(SIN(RADIANS(dst.latitude - src.latitude) / 2), 2)
            + COS(RADIANS(src.latitude)) * COS(RADIANS(dst.latitude))
            * POWER(SIN(RADIANS(dst.longitude - src.longitude) / 2), 2)
        ))), 0)
    WHERE r.source_airport_id = %s OR r.dest_airport_id = %s
"""

# 4.4 Aynı rotaların süresini mesafeden hesaplar (800 km/sa + 30 dk)
UPDATE_ROUTE_DURATIONS = """
    UPDATE route
    SET est_duration_min = ROUND(distance_km / 800e0 * 60) + 30
    WHERE source_airport_id = %s OR dest_airport_id = %s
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
