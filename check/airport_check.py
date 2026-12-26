# Author: Barış İncekarasulu
# airports.dat verisini schema/airport.sql kurallarına göre kontrol eder
import csv
import re
from collections import Counter

NULL = "\\N"
VALID_DST = {"E", "A", "S", "O", "Z", "N", "U"}
VALID_TYPES = {"airport", "station", "port", "unknown"}
VALID_SOURCES = {"OurAirports", "Legacy", "User"}


def to_float(val):
    # Değeri float'a çevirir, olmazsa None döner
    try:
        return float(val)
    except ValueError:
        return None


total = 0
errors = Counter()
airport_ids = Counter()
iata_codes = Counter()
icao_codes = Counter()
missing_iata = 0
missing_icao = 0

with open("data/airports.dat", encoding="utf-8") as f:
    for row in csv.reader(f):
        total += 1
        if len(row) < 14:
            errors["Eksik sutunlu satir"] += 1
            continue

        aid, name, city, country, iata, icao = row[:6]
        lat, lon, alt, tz = (to_float(v) for v in row[6:10])
        dst, tz_name, airport_type, source = row[10:14]

        airport_ids[aid] += 1

        if name == NULL or not name.strip():
            errors["Eksik havalimani adi"] += 1
        if country == NULL or not country.strip():
            errors["Eksik ulke"] += 1

        if iata == NULL:
            missing_iata += 1
        else:
            iata_codes[iata] += 1
            if not re.fullmatch(r"[A-Z0-9]{3}", iata):
                errors["Hatali IATA formati"] += 1

        if icao == NULL:
            missing_icao += 1
        else:
            icao_codes[icao] += 1
            if not re.fullmatch(r"[A-Z0-9]{3,4}", icao):
                errors["Hatali ICAO formati"] += 1

        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            errors["Hatali koordinat"] += 1
        if row[8] != NULL and (alt is None or not -1500 <= alt <= 30000):
            errors["Hatali rakim"] += 1
        if row[9] != NULL and (tz is None or not -12 <= tz <= 14):
            errors["Hatali saat dilimi"] += 1
        if dst != NULL and dst not in VALID_DST:
            errors["Hatali DST kodu"] += 1
        if airport_type not in VALID_TYPES:
            errors["Hatali havalimani tipi"] += 1
        if source not in VALID_SOURCES:
            errors["Hatali veri kaynagi"] += 1

print("Toplam satir:", total)
print("Tekrar eden airport_id:", sum(1 for c in airport_ids.values() if c > 1))
print("Tekrar eden IATA kodu:", sum(1 for c in iata_codes.values() if c > 1))
print("Tekrar eden ICAO kodu:", sum(1 for c in icao_codes.values() if c > 1))
print("Eksik IATA kodu (\\N):", missing_iata)
print("Eksik ICAO kodu (\\N):", missing_icao)

if errors:
    print("Kurallara uymayan satirlar:")
    for rule, count in errors.most_common():
        print(f"    {rule}: {count}")
else:
    print("Tum satirlar kurallara uyuyor.")
