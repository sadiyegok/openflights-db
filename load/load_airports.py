# Author: Barış İncekarasulu
import csv
import os
from collections import Counter

import mysql.connector
from mysql.connector import errorcode
from dotenv import load_dotenv

# .env dosyasındaki ayarları yükle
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
BATCH_SIZE = 500

# Atlama nedenleri
SKIP_BAD_ROW = "Eksik sutunlu satir"
SKIP_NO_NAME = "Havalimani adi yok"
SKIP_BAD_COORD = "Koordinat yok / hatali / aralik disi"
SKIP_NO_COUNTRY = "Ulke country tablosunda bulunamadi"

# Havalimanını ekler, varsa günceller
INSERT_SQL = """
    INSERT INTO airport (
        airport_id, country_id, name, city, iata_code, icao_code,
        latitude, longitude, altitude_ft, time_zone_id, dst,
        airport_type, data_source
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) AS new
    ON DUPLICATE KEY UPDATE
        country_id   = new.country_id,
        name         = new.name,
        city         = new.city,
        iata_code    = new.iata_code,
        icao_code    = new.icao_code,
        latitude     = new.latitude,
        longitude    = new.longitude,
        altitude_ft  = new.altitude_ft,
        time_zone_id = new.time_zone_id,
        dst          = new.dst,
        airport_type = new.airport_type,
        data_source  = new.data_source
"""


def clean_val(val):
    # \N, boş ve "-" değerlerini None yapar
    if val is None:
        return None
    val = val.strip()
    if val == r"\N" or val == "" or val == "-":
        return None
    return val


def to_float(val):
    # Değeri float'a çevirir, olmazsa None döner
    val = clean_val(val)
    if val is None:
        return None
    try:
        return float(val)
    except ValueError:
        return None


def time_zone_id(cur, tz_map, tz_name, offset):
    # Saat diliminin id'sini verir, tabloda yoksa ekler
    if tz_name is None and offset is None:
        return None
    key = (tz_name, offset)
    if key not in tz_map:
        cur.execute("INSERT INTO time_zone (tz_name, utc_offset) VALUES (%s, %s);", key)
        tz_map[key] = cur.lastrowid
    return tz_map[key]


def load_time_zone_map(cur):
    # (ad, fark) -> time_zone_id
    cur.execute("SELECT time_zone_id, tz_name, utc_offset FROM time_zone;")
    return {(name, None if offset is None else float(offset)): tz_id
            for tz_id, name, offset in cur.fetchall()}


def parse_row(row, country_map, cur, tz_map):
    # Satırı tabloya uygun tuple'a çevirir; atlanacaksa (None, neden) döner
    if not row or len(row) < 14:
        return None, SKIP_BAD_ROW

    try:
        airport_id = int(row[0])
    except ValueError:
        return None, SKIP_BAD_ROW

    name = clean_val(row[1])
    if name is None:
        return None, SKIP_NO_NAME

    latitude = to_float(row[6])
    longitude = to_float(row[7])
    if (latitude is None or longitude is None
            or not -90 <= latitude <= 90 or not -180 <= longitude <= 180):
        return None, SKIP_BAD_COORD

    # Ülke adını country_id ile eşleştir
    country_name = clean_val(row[3])
    country_id = country_map.get(country_name.lower()) if country_name else None
    if country_id is None:
        return None, SKIP_NO_COUNTRY

    city = clean_val(row[2])
    iata_code = clean_val(row[4])
    icao_code = clean_val(row[5])

    altitude = to_float(row[8])
    altitude_ft = int(round(altitude)) if altitude is not None else None

    tz_id = time_zone_id(cur, tz_map, clean_val(row[11]), to_float(row[9]))

    dst_raw = clean_val(row[10])
    dst = dst_raw.upper() if dst_raw and dst_raw.upper() in VALID_DST else None

    airport_type = clean_val(row[12])
    data_source = clean_val(row[13])

    values = (
        airport_id, country_id, name, city, iata_code, icao_code,
        latitude, longitude, altitude_ft, tz_id, dst,
        airport_type, data_source
    )
    return values, None


def load_country_map(cur):
    # Ülke adı (küçük harf) -> country_id
    cur.execute("SELECT country_id, name FROM country;")
    return {name.strip().lower(): cid for cid, name in cur.fetchall() if name}


def load_airports():
    # airports.dat dosyasını airport tablosuna yükler
    if not os.path.exists(DATA_PATH):
        print(f"Hata: Veri dosyasi bulunamadi -> {DATA_PATH}")
        return

    print("MySQL veritabanina baglaniliyor...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    try:
        try:
            country_map = load_country_map(cur)
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_NO_SUCH_TABLE:
                print("Hata: 'country' tablosu bulunamadi. Once country tablosunu olusturup doldurun.")
                return
            raise

        if not country_map:
            print("Hata: 'country' tablosu bos. Once country tablosunu doldurun.")
            return

        tz_map = load_time_zone_map(cur)
        total = 0
        loaded = 0
        skipped = Counter()
        unmatched_countries = Counter()
        batch = []

        with open(DATA_PATH, mode="r", encoding="utf-8") as f:
            for row in csv.reader(f):
                total += 1
                values, reason = parse_row(row, country_map, cur, tz_map)
                if reason:
                    skipped[reason] += 1
                    if reason == SKIP_NO_COUNTRY:
                        unmatched_countries[clean_val(row[3]) or "(bos)"] += 1
                    continue

                # 500'lük gruplar halinde ekle
                batch.append(values)
                if len(batch) >= BATCH_SIZE:
                    cur.executemany(INSERT_SQL, batch)
                    loaded += len(batch)
                    batch = []

        if batch:
            cur.executemany(INSERT_SQL, batch)
            loaded += len(batch)

        conn.commit()
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Hata: Veritabani islemi basarisiz, degisiklikler geri alindi -> {err}")
        raise
    finally:
        cur.close()
        conn.close()

    print(f"Basarili: Toplam {loaded} havalimani kaydi MySQL veritabanina aktarildi (eklendi/guncellendi).")
    print(f"Dosyadaki satir sayisi: {total}")
    for reason, count in skipped.most_common():
        print(f"Rapor Notu: Atlanan satir ({reason}): {count}")
    if unmatched_countries:
        print("Eslesmeyen ulke adlari (en cok 10):")
        for name, count in unmatched_countries.most_common(10):
            print(f"    {name}: {count}")


if __name__ == "__main__":
    load_airports()
