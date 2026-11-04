-- Schema for Airlines table (OpenFlights dataset)
-- Author: Seyma Bozuntu (Member 2)

CREATE TABLE IF NOT EXISTS airlines (
    airline_id INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    alias VARCHAR(255),
    iata VARCHAR(3),
    icao VARCHAR(10),
    callsign VARCHAR(255),
    country VARCHAR(100),
    active CHAR(1) CHECK (active IN ('Y', 'N'))
);
