-- =========================================
-- AIRPORT TABLE (OpenFlights dataset - MySQL)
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
    dst           CHAR(1) CHECK (dst IN ('E', 'A', 'S', 'O', 'Z', 'N', 'U')),
    tz_timezone   VARCHAR(64),
    airport_type  VARCHAR(30),
    data_source   VARCHAR(50),

    CONSTRAINT fk_airport_country
        FOREIGN KEY (country_id)
        REFERENCES country(country_id)
        ON DELETE SET NULL
);