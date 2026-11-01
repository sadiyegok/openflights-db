CREATE TABLE route (
  route_id          INT AUTO_INCREMENT,      -- her rotanın benzersiz numarası (PK)
  airline_id        INT,                     -- hangi havayolu (airline tablosuna bağlı)
  source_airport_id INT,                     -- kalkış havalimanı (airport tablosuna bağlı)
  dest_airport_id   INT,                     -- varış havalimanı (airport tablosuna bağlı)
  codeshare         BOOLEAN DEFAULT FALSE,   -- ortak uçuş mu
  stops             TINYINT DEFAULT 0,       -- aktarma sayısı
  distance_km       INT,                     -- mesafe (km)
  est_duration_min  INT,                     -- tahmini süre (dakika)
  status            VARCHAR(20) DEFAULT 'active',
  PRIMARY KEY (route_id),
  FOREIGN KEY (airline_id)        REFERENCES airline(airline_id),
  FOREIGN KEY (source_airport_id) REFERENCES airport(airport_id),
  FOREIGN KEY (dest_airport_id)   REFERENCES airport(airport_id)
);

-- Rota ile uçak arasındaki eşleşme tablosu
CREATE TABLE route_plane (
  route_id  INT,   -- hangi rota (route tablosuna bağlı)
  plane_id  INT,   -- hangi uçak (plane tablosuna bağlı)
  PRIMARY KEY (route_id, plane_id),  
  FOREIGN KEY (route_id) REFERENCES route(route_id) ON DELETE CASCADE,
  FOREIGN KEY (plane_id) REFERENCES plane(plane_id) ON DELETE CASCADE
);
