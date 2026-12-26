# Author: Eren Suslu
# Ülke modülünün ham SQL sorguları (ORM yok, hepsi parametreli)

# ---------- CREATE ----------
INSERT_COUNTRY = """
    INSERT INTO country (name, iso_code, dafif_code)
    VALUES (%s, %s, %s)
"""

# ---------- READ ----------
# Filtreli arama (NULL = filtre kullanılmaz)
SEARCH_COUNTRIES = """
    SELECT country_id, name, iso_code, dafif_code
    FROM country
    WHERE (%s IS NULL OR name LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR iso_code = %s)
      AND (%s IS NULL OR dafif_code = %s)
    ORDER BY name
    LIMIT %s OFFSET %s
"""

COUNT_COUNTRIES = """
    SELECT COUNT(*) AS total
    FROM country
    WHERE (%s IS NULL OR name LIKE CONCAT('%', %s, '%'))
      AND (%s IS NULL OR iso_code = %s)
      AND (%s IS NULL OR dafif_code = %s)
"""

GET_COUNTRY = """
    SELECT country_id, name, iso_code, dafif_code
    FROM country
    WHERE country_id = %s
"""

# Bu ülkeye bağlı havalimanı ve havayolu sayısı (alt sorgular)
COUNT_USAGE = """
    SELECT
        (SELECT COUNT(*) FROM airport  WHERE country_id = %s) AS airport_count,
        (SELECT COUNT(*) FROM airlines WHERE country_id = %s) AS airline_count
"""

# Aynı ad veya ISO kodu başka bir ülkede var mı
FIND_CONFLICTS = """
    SELECT name, iso_code
    FROM country
    WHERE (name = %s OR iso_code = %s)
      AND (%s IS NULL OR country_id <> %s)
"""

# ---------- İstatistik (JOIN + GROUP BY + HAVING) ----------
# En az %s havalimanı olan ülkeler: havalimanı ve kalkış rotası sayısı
STATS_ROUTES_BY_COUNTRY = """
    SELECT
        c.country_id, c.name,
        COUNT(DISTINCT a.airport_id) AS airport_count,
        COUNT(r.route_id) AS departure_count
    FROM country c
    JOIN airport a ON a.country_id = c.country_id
    LEFT JOIN route r ON r.source_airport_id = a.airport_id
    GROUP BY c.country_id, c.name
    HAVING COUNT(DISTINCT a.airport_id) >= %s
    ORDER BY departure_count DESC, c.name
    LIMIT %s
"""

# ---------- UPDATE ----------
UPDATE_COUNTRY = """
    UPDATE country
    SET name = %s, iso_code = %s, dafif_code = %s
    WHERE country_id = %s
"""

# ---------- DELETE ----------
DELETE_COUNTRY = """
    DELETE FROM country
    WHERE country_id = %s
"""
