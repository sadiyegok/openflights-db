-- =========================================
-- TIME_ZONE TABLE (OpenFlights dataset - MySQL 8)
-- Author: Barış İncekarasulu
-- Run this file before airport.sql
-- =========================================

CREATE TABLE IF NOT EXISTS time_zone (
    time_zone_id  INT PRIMARY KEY AUTO_INCREMENT,
    tz_name       VARCHAR(64) COLLATE utf8mb4_bin,
    utc_offset    DECIMAL(4, 2),

    -- Same name and offset cannot repeat
    CONSTRAINT uq_time_zone UNIQUE (tz_name, utc_offset),

    -- UTC offset
    CONSTRAINT chk_time_zone_offset
        CHECK (utc_offset IS NULL OR utc_offset BETWEEN -12 AND 14)
);
