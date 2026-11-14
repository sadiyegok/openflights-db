-- =========================================
-- ROUTE TABLE
-- One row = one flight line of an airline between two airports
-- =========================================
CREATE TABLE route (
  route_id          INT AUTO_INCREMENT,          -- unique number of each route
  airline_id        INT,                         -- which airline (linked to airline table)
  source_airport_id INT NOT NULL,                -- departure airport (linked to airport table)
  dest_airport_id   INT NOT NULL,                -- arrival airport (linked to airport table)
  codeshare         BOOLEAN DEFAULT FALSE,       -- is it a shared flight with another airline
  stops             TINYINT DEFAULT 0,           -- number of stops
  distance_km       INT,                         -- distance in km
  est_duration_min  INT,                         -- estimated flight time in minutes
  status            VARCHAR(20) DEFAULT 'active',

  PRIMARY KEY (route_id),

  -- the same airline cannot have the same route twice
  UNIQUE (airline_id, source_airport_id, dest_airport_id),

  -- rules for the values
  CHECK (source_airport_id <> dest_airport_id),          -- departure and arrival must be different
  CHECK (stops >= 0),                                    -- stops cannot be negative
  CHECK (distance_km > 0),                               -- distance must be positive
  CHECK (est_duration_min > 0),                          -- duration must be positive
  CHECK (status IN ('active', 'seasonal', 'suspended')), -- only these 3 values are allowed

  -- links to other tables
  -- RESTRICT: an airport or airline cannot be deleted if it still has routes
  FOREIGN KEY (airline_id)        REFERENCES airline(airline_id) ON DELETE RESTRICT,
  FOREIGN KEY (source_airport_id) REFERENCES airport(airport_id) ON DELETE RESTRICT,
  FOREIGN KEY (dest_airport_id)   REFERENCES airport(airport_id) ON DELETE RESTRICT
);

-- =========================================
-- ROUTE_PLANE TABLE
-- Which planes are used on which route
-- (one route can use many planes, one plane can fly many routes)
-- =========================================
CREATE TABLE route_plane (
  route_id  INT,   -- which route (linked to route table)
  plane_id  INT,   -- which plane (linked to plane table)
  PRIMARY KEY (route_id, plane_id),   -- the same pair cannot be added twice
  FOREIGN KEY (route_id) REFERENCES route(route_id) ON DELETE CASCADE,
  FOREIGN KEY (plane_id) REFERENCES plane(plane_id) ON DELETE CASCADE
);
