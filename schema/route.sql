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
