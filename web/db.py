# Author: Barış İncekarasulu
import os
from contextlib import contextmanager

import mysql.connector
from dotenv import load_dotenv

# .env dosyasındaki ayarları yükle
load_dotenv()


def get_db_config():
    # Bağlantı ayarlarını .env'den okur
    db_password = os.getenv("DB_PASSWORD")
    if not db_password:
        raise RuntimeError("DB_PASSWORD not found. Please check your .env file.")
    return {
        "database": os.getenv("DB_NAME", "openflights_db"),
        "user": os.getenv("DB_USER", "root"),
        "password": db_password,
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
    }


@contextmanager
def get_cursor(commit=False):
    # Bağlantı açar, satırları dict olarak döndüren cursor verir, sonunda kapatır
    conn = mysql.connector.connect(**get_db_config())
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
