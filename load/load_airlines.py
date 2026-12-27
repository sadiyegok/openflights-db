# Author: Şeyma Bozuntu
import csv
import os
from collections import Counter

import mysql.connector
from mysql.connector import errorcode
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

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airlines.dat")
BATCH_SIZE = 500

INSERT_SQL = """
    INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country_id, active)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s) AS new
    ON DUPLICATE KEY UPDATE
        name       = new.name,
        alias      = new.alias,
        iata       = new.iata,
        icao       = new.icao,
        callsign   = new.callsign,
        country_id = new.country_id,
        active     = new.active
"""


def clean_val(val):
    if val is None:
        return None
    val = val.strip()
    if val == r"\N" or val == "" or val == "-":
        return None
    return val


def load_country_map(cur):
    # Ülke adı (küçük harf) -> country_id
    cur.execute("SELECT country_id, name FROM country;")
    return {name.strip().lower(): cid for cid, name in cur.fetchall() if name}


def load_airlines():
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
                print("Hata: 'country' tablosu bulunamadi. Once schema/country.sql dosyasini calistirip tabloyu doldurun.")
                return
            raise

        if not country_map:
            print("Hata: 'country' tablosu bos. Once country tablosunu doldurun.")
            return

        inserted_count = 0
        unmatched_countries = Counter()
        batch = []

        with open(DATA_PATH, mode="r", encoding="utf-8") as f:
            for row in csv.reader(f):
                if not row or len(row) < 8:
                    continue

                airline_id = int(row[0])
                name = row[1].strip()
                alias = clean_val(row[2])
                iata = clean_val(row[3])
                icao = clean_val(row[4])
                callsign = clean_val(row[5])

                country_name = clean_val(row[6])
                country_id = country_map.get(country_name.lower()) if country_name else None
                if country_name and country_id is None:
                    unmatched_countries[country_name] += 1

                active_raw = clean_val(row[7])
                active = active_raw.upper() if active_raw else "N"
                if active not in ("Y", "N"):
                    active = "N"

                batch.append((airline_id, name, alias, iata, icao, callsign, country_id, active))
                if len(batch) >= BATCH_SIZE:
                    cur.executemany(INSERT_SQL, batch)
                    inserted_count += len(batch)
                    batch = []

        if batch:
            cur.executemany(INSERT_SQL, batch)
            inserted_count += len(batch)

        conn.commit()
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Hata: Veritabani islemi basarisiz, degisiklikler geri alindi -> {err}")
        raise
    finally:
        cur.close()
        conn.close()

    print(f"Basarili: Toplam {inserted_count} havayolu kaydi MySQL veritabanina aktarildi.")
    if unmatched_countries:
        print(f"Not: {sum(unmatched_countries.values())} satirin ulkesi country tablosunda bulunamadigi icin country_id = NULL atandi.")


if __name__ == "__main__":
    load_airlines()