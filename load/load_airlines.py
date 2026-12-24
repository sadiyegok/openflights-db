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

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "airlines.dat")

def clean_val(val):
    if val is None:
        return None
    val = val.strip()
    if val == r"\N" or val == "" or val == "-":
        return None
    return val

def load_airlines():
    if not os.path.exists(DATA_PATH):
        print(f"Hata: Veri dosyasi bulunamadi -> {DATA_PATH}")
        return

    print("MySQL veritabanina baglaniliyor...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    inserted_count = 0
    with open(DATA_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or len(row) < 8:
                continue

            airline_id = int(row[0])
            name = row[1].strip()
            alias = clean_val(row[2])
            iata = clean_val(row[3])
            icao = clean_val(row[4])
            callsign = clean_val(row[5])
            country = clean_val(row[6])
            
            active_raw = clean_val(row[7])
            active = active_raw.upper() if active_raw else "N"
            if active not in ("Y", "N"):
                active = "N"

            # Parametreli Ham SQL INSERT (MySQL syntax, ORM yok)
            cur.execute("""
                INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country, active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    name = VALUES(name),
                    alias = VALUES(alias),
                    iata = VALUES(iata),
                    icao = VALUES(icao),
                    callsign = VALUES(callsign),
                    country = VALUES(country),
                    active = VALUES(active);
            """, (airline_id, name, alias, iata, icao, callsign, country, active))
            
            inserted_count += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"Basarili: Toplam {inserted_count} havayolu kaydi MySQL veritabanina aktarildi.")

if __name__ == "__main__":
    load_airlines()