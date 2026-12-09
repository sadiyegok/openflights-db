-- =========================================
-- AIRPORT TABLE (OpenFlights dataset - MySQL 8.0.16+)
-- Author: Baris Incekarasulu
-- =========================================

CREATE TABLE IF NOT EXISTS airport (
    airport_id    INT PRIMARY KEY,
    country_id    INT,
    name          VARCHAR(255) NOT NULL,
    city          VARCHAR(150),
    iata_code     CHAR(3),
    icao_code     CHAR(4),
    latitude      DECIMAL(9, 6) NOT NULL,
    longitude     DECIMAL(9, 6) NOT NULL,
    altitude_ft   INT,
    timezone      DECIMAL(4, 2),
    dst           CHAR(1),
    tz_timezone   VARCHAR(64),
    airport_type  VARCHAR(30) NOT NULL DEFAULT 'airport',
    data_source   VARCHAR(50) NOT NULL DEFAULT 'User',

    -- Codes cannot repeat (NULL is allowed many times)
    CONSTRAINT uq_airport_iata UNIQUE (iata_code),
    CONSTRAINT uq_airport_icao UNIQUE (icao_code),

    -- Name cannot be empty
    CONSTRAINT chk_airport_name
        CHECK (TRIM(name) <> ''),

    -- IATA: 3 uppercase letters/digits
    CONSTRAINT chk_airport_iata
        CHECK (iata_code IS NULL OR REGEXP_LIKE(iata_code, '^[A-Z0-9]{3}$', 'c')),

    -- ICAO: 3-4 uppercase letters/digits
    CONSTRAINT chk_airport_icao
        CHECK (icao_code IS NULL OR REGEXP_LIKE(icao_code, '^[A-Z0-9]{3,4}$', 'c')),

    -- Valid coordinates
    CONSTRAINT chk_airport_latitude
        CHECK (latitude BETWEEN -90 AND 90),
    CONSTRAINT chk_airport_longitude
        CHECK (longitude BETWEEN -180 AND 180),

    -- Altitude between Dead Sea level and the highest mountains
    CONSTRAINT chk_airport_altitude
        CHECK (altitude_ft IS NULL OR altitude_ft BETWEEN -1500 AND 30000),

    -- UTC offset
    CONSTRAINT chk_airport_timezone
        CHECK (timezone IS NULL OR timezone BETWEEN -12 AND 14),

    -- DST codes from OpenFlights
    CONSTRAINT chk_airport_dst
        CHECK (dst IS NULL OR dst IN ('E', 'A', 'S', 'O', 'Z', 'N', 'U')),

    -- Types from OpenFlights
    CONSTRAINT chk_airport_type
        CHECK (airport_type IN ('airport', 'station', 'port', 'unknown')),

    -- Sources from OpenFlights (User = added from the website)
    CONSTRAINT chk_airport_source
        CHECK (data_source IN ('OurAirports', 'Legacy', 'User')),

    CONSTRAINT fk_airport_country
        FOREIGN KEY (country_id)
        REFERENCES country(country_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,

    -- Faster search by name and city
    INDEX idx_airport_name (name),
    INDEX idx_airport_city (city)
);
