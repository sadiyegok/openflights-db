-- Plane table (OpenFlights dataset - MySQL)
-- Author: Cansu Kurtulan

CREATE TABLE IF NOT EXISTS plane (
    plane_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    manufacturer VARCHAR(150),
    iata_code VARCHAR(3),
    icao_code VARCHAR(4),

    CONSTRAINT chk_plane_name
        CHECK (TRIM(name) <> ''),

    CONSTRAINT chk_plane_manufacturer
        CHECK (manufacturer IS NULL OR TRIM(manufacturer) <> ''),

    CONSTRAINT chk_plane_iata
        CHECK (
            iata_code IS NULL OR
            REGEXP_LIKE(iata_code, '^[A-Z0-9]{3}$', 'c')
        ),

    CONSTRAINT chk_plane_icao
        CHECK (
            icao_code IS NULL OR
            REGEXP_LIKE(icao_code, '^[A-Z0-9]{2,4}$', 'c')
        ),

    INDEX idx_plane_name (name),
    INDEX idx_plane_manufacturer (manufacturer),
    INDEX idx_plane_iata (iata_code),
    INDEX idx_plane_icao (icao_code)
);
