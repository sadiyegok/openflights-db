-- Schema for Airlines table (OpenFlights dataset - MySQL 8)
-- Author: Seyma Bozuntu
-- Run schema/country.sql before this file

CREATE TABLE IF NOT EXISTS airlines (
    airline_id INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    alias VARCHAR(255),
    iata VARCHAR(3),
    icao VARCHAR(5),
    callsign VARCHAR(255),
    country_id INT,
    active CHAR(1) CHECK (active IN ('Y', 'N')),

    CONSTRAINT fk_airlines_country
        FOREIGN KEY (country_id)
        REFERENCES country(country_id)
        ON DELETE SET NULL
);