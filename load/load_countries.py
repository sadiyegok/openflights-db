# Author: Eren Suslu
# data/countries.dat dosyasını country tablosuna yükler (diğer yükleyicilerden ÖNCE çalışır)
import csv
import os
import sys

# Proje kökünü yola ekler, böylece web.db içindeki ortak bağlantı kullanılabilir
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

from web.db import get_cursor  # noqa: E402

DATA_PATH = os.path.join(ROOT, "data", "countries.dat")

# Ülke zaten varsa kodlarını günceller, yoksa ekler (script tekrar çalıştırılabilir)
UPSERT = """
    INSERT INTO country (name, iso_code, dafif_code)
    VALUES (%s, %s, %s) AS new
    ON DUPLICATE KEY UPDATE
        iso_code   = new.iso_code,
        dafif_code = new.dafif_code
"""


def clean(value):
    # \N ve boş değeri None (SQL NULL) yapar
    value = value.strip()
    return None if value in ("", r"\N") else value


def read_countries():
    # Aynı ülke iki kez geçiyorsa (India, Palestine) tek satır bırakır
    countries = {}
    with open(DATA_PATH, encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) != 3:
                continue
            name, iso_code, dafif_code = (clean(v) for v in row)
            # İlk satır kalır; ISO ve DAFIF kodu aynı olan satır varsa o tercih edilir
            if name not in countries or iso_code == dafif_code:
                countries[name] = (name, iso_code, dafif_code)
    return list(countries.values())


def load_countries():
    rows = read_countries()
    with get_cursor(commit=True) as cur:
        cur.executemany(UPSERT, rows)
    print(f"{len(rows)} ulke yuklendi / guncellendi.")


if __name__ == "__main__":
    load_countries()
