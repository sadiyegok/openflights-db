# Author: Şeyma Bozuntu
# airlines.dat verisini schema/airlines.sql kurallarına göre kontrol eder
import csv
import os
import re
from collections import Counter

NULL_VALUES = {"\\N", "", "-"}
VALID_ACTIVE = {"Y", "N"}

# countries.dat varsa geçerli ülke isimlerini yükle
valid_countries = set()
if os.path.exists("data/countries.dat"):
    with open("data/countries.dat", encoding="utf-8") as f:
        for row in csv.reader(f):
            if row:
                valid_countries.add(row[0].strip())

total = 0
errors = Counter()
airline_ids = Counter()
iata_codes = Counter()
icao_codes = Counter()

missing_iata = 0
missing_icao = 0
missing_country = 0
unknown_country = 0
active_count = 0
inactive_count = 0

with open("data/airlines.dat", encoding="utf-8") as f:
    for row in csv.reader(f):
        total += 1
        if len(row) < 8:
            errors["Eksik sutunlu satir"] += 1
            continue

        aid, name, alias, iata, icao, callsign, country, active = row[:8]

        airline_ids[aid] += 1
        try:
            if int(aid) < 0:
                errors["Negatif airline_id (ornek: -1)"] += 1
        except ValueError:
            errors["Sayisal olmayan airline_id"] += 1

        if name in NULL_VALUES or not name.strip():
            errors["Eksik havayolu adi"] += 1

        if iata in NULL_VALUES:
            missing_iata += 1
        else:
            iata_codes[iata] += 1
            if not re.fullmatch(r"[A-Z0-9]{2}", iata):
                errors["Hatali IATA formati"] += 1

        if icao in NULL_VALUES:
            missing_icao += 1
        else:
            icao_codes[icao] += 1
            if not re.fullmatch(r"[A-Z0-9]{3}", icao):
                errors["Hatali ICAO formati"] += 1

        if country in NULL_VALUES or not country.strip():
            missing_country += 1
        elif valid_countries and country.strip() not in valid_countries:
            unknown_country += 1

        if active == "Y":
            active_count += 1
        elif active == "N":
            inactive_count += 1
        else:
            errors["Hatali active degeri (Y/N disinda)"] += 1

print("Toplam satir:", total)
print("Aktif havayolu (Y):", active_count)
print("Pasif havayolu (N):", inactive_count)
print("Tekrar eden airline_id:", sum(1 for c in airline_ids.values() if c > 1))
print("Tekrar eden IATA kodu:", sum(1 for c in iata_codes.values() if c > 1))
print("Tekrar eden ICAO kodu:", sum(1 for c in icao_codes.values() if c > 1))
print("Eksik IATA kodu:", missing_iata)
print("Eksik ICAO kodu:", missing_icao)
print("Eksik ulke:", missing_country)
if valid_countries:
    print("countries.dat icinde bulunmayan ulke satiri:", unknown_country)

if errors:
    print("Kurallara uymayan satirlar:")
    for rule, count in errors.most_common():
        print(f"    {rule}: {count}")
else:
    print("Tum satirlar kurallara uyuyor.")