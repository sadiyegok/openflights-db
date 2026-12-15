import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "openflights"),
    )


def list_airlines(limit=50, offset=0):
    query = """
        SELECT airline_id, name, alias, iata, icao, callsign, country, active
        FROM airlines
        ORDER BY name ASC
        LIMIT %s OFFSET %s
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, (limit, offset))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def search_airlines(name=None, country=None, iata=None, icao=None, active=None):
    query = """
        SELECT airline_id, name, alias, iata, icao, callsign, country, active
        FROM airlines
        WHERE (%s IS NULL OR name LIKE CONCAT('%%', %s, '%%'))
          AND (%s IS NULL OR country = %s)
          AND (%s IS NULL OR iata = %s)
          AND (%s IS NULL OR icao = %s)
          AND (%s IS NULL OR active = %s)
        ORDER BY name ASC
    """
    params = (
        name, name,
        country, country,
        iata, iata,
        icao, icao,
        active, active,
    )
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def create_airline(airline_id, name, alias, iata, icao, callsign, country, active):
    query = """
        INSERT INTO airlines (airline_id, name, alias, iata, icao, callsign, country, active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (airline_id, name, alias, iata, icao, callsign, country, active))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def update_airline(airline_id, name, alias, iata, icao, callsign, country, active):
    query = """
        UPDATE airlines
        SET name = %s,
            alias = %s,
            iata = %s,
            icao = %s,
            callsign = %s,
            country = %s,
            active = %s
        WHERE airline_id = %s
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (name, alias, iata, icao, callsign, country, active, airline_id))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def delete_airline(airline_id):
    query = "DELETE FROM airlines WHERE airline_id = %s"
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (airline_id,))
        conn.commit()
    finally:
        cursor.close()
        conn.close()
