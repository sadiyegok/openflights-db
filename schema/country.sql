-- =========================================
-- COUNTRY TABLE (OpenFlights dataset - MySQL 8)
-- Author: Eren Suslu
-- Run this file before airport.sql
-- =========================================

CREATE TABLE IF NOT EXISTS country (
    country_id  INT PRIMARY KEY AUTO_INCREMENT,
    name        VARCHAR(100) NOT NULL,
    iso_code    CHAR(2),
    dafif_code  CHAR(2),

    -- Names and ISO codes cannot repeat (NULL is allowed many times)
    CONSTRAINT uq_country_name UNIQUE (name),
    CONSTRAINT uq_country_iso UNIQUE (iso_code)
);
