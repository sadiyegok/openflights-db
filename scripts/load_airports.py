import csv
import os
import mysql.connector
from dotenv import load_dotenv

# .env dosyasındaki ortam değişkenlerini yükle
load_dotenv()

db_password = os.getenv("DB_PASSWORD")
if not db_password:
    raise ValueError("Hata: DB_PASSWORD bulunamadi! Lutfen .env dosyasini kontrol edin.")

DB_CONFIG = {
    "database": os.getenv("DB_NAME", "openflights_db"),
    "user": os.getenv("DB_USER", "root"),
    "password": db_password,
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306"))
}

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airports.dat")
VALID_DST = {"E", "A", "S", "O", "Z", "N", "U"}


def clean_val(val):
    if val is None:
        return None
    val = val.strip()
    if val == r"\N" or val == "" or val == "-":
        return None
    return val


def load_airports():
    if not os.path.exists(DATA_PATH):
        print(f"Hata: Veri dosyasi bulunamadi -> {DATA_PATH}")
        return

    print("MySQL veritabanina baglaniliyor...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    # country tablosundan ulke adi -> country_id eslestirme haritasini cek
    cur.execute("SELECT country_id, name FROM country;")
    country_map = {name.strip().lower(): cid for cid, name in cur.fetchall() if name}

    inserted_count = 0
    skipped_fk_count = 0

    with open(DATA_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or len(row) < 14:
                continue

            airport_id = int(row[0])
            name = row[1].strip()
            city = clean_val(row[2])
            country_name = clean_val(row[3])

            # Ulke adini country_id ile eslestir (Ortak Plan Kural 6 & 7)
            country_id = country_map.get(country_name.lower()) if country_name else None
            if country_id is None:
                skipped_fk_count += 1
                continue

            iata_raw = clean_val(row[4])
            iata_code = iata_raw if iata_raw and len(iata_raw) == 3 else None

            icao_raw = clean_val(row[5])
            icao_code = icao_raw if icao_raw and len(icao_raw) == 4 else None

            lat_raw = clean_val(row[6])
            lon_raw = clean_val(row[7])
            if lat_raw is None or lon_raw is None:
                continue
            latitude = float(lat_raw)
            longitude = float(lon_raw)

            alt_raw = clean_val(row[8])
            altitude_ft = int(float(alt_raw)) if alt_raw is not None else None

            tz_raw = clean_val(row[9])
            timezone = float(tz_raw) if tz_raw is not None else None

            dst_raw = clean_val(row[10])
            dst = dst_raw.upper() if dst_raw and dst_raw.upper() in VALID_DST else None

            tz_timezone = clean_val(row[11])
            airport_type = clean_val(row[12])
            data_source = clean_val(row[13])

            # Parametreli Ham SQL INSERT (MySQL syntax, ORM yok)
            cur.execute("""
                INSERT INTO airport (
                    airport_id, country_id, name, city, iata_code, icao_code,
                    latitude, longitude, altitude_ft, timezone, dst,
                    tz_timezone, airport_type, data_source
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    country_id = VALUES(country_id),
                    name = VALUES(name),
                    city = VALUES(city),
                    iata_code = VALUES(iata_code),
                    icao_code = VALUES(icao_code),
                    latitude = VALUES(latitude),
                    longitude = VALUES(longitude),
                    altitude_ft = VALUES(altitude_ft),
                    timezone = VALUES(timezone),
                    dst = VALUES(dst),
                    tz_timezone = VALUES(tz_timezone),
                    airport_type = VALUES(airport_type),
                    data_source = VALUES(data_source);
            """, (
                airport_id, country_id, name, city, iata_code, icao_code,
                latitude, longitude, altitude_ft, timezone, dst,
                tz_timezone, airport_type, data_source
            ))

            inserted_count += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"Basarili: Toplam {inserted_count} havalimani kaydi MySQL veritabanina aktarildi.")
    print(f"Rapor Notu: Ulke eslesmesi bulunamadigi icin atlanan satir sayisi: {skipped_fk_count}")


if __name__ == "__main__":
    load_airports()