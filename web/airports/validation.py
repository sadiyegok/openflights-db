# Author: Barış İncekarasulu
import re

# DST kodları ve anlamları
DST_CHOICES = {
    "E": "Europe",
    "A": "US/Canada",
    "S": "South America",
    "O": "Australia",
    "Z": "New Zealand",
    "N": "None",
    "U": "Unknown",
}
AIRPORT_TYPES = ("airport", "station", "port", "unknown")


def _clean(source, field):
    # Boşlukları siler, boş değeri None yapar
    return source.get(field, "").strip() or None


def _clean_code(source, field):
    # Kodu temizler ve büyük harfe çevirir
    value = _clean(source, field)
    return value.upper() if value else None


def _to_int(value):
    # Metni tam sayıya çevirir, olmazsa None döner
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_filters(args):
    # Arama formundaki filtreleri okur (None = filtre kullanılmaz)
    return {
        "name": _clean(args, "name"),
        "city": _clean(args, "city"),
        "country_id": _to_int(args.get("country_id")),
        "iata_code": _clean_code(args, "iata_code"),
        "icao_code": _clean_code(args, "icao_code"),
    }


def validate_airport(form, country_ids):
    # Formu kontrol eder: (kaydedilecek değerler, {alan: hata mesajı}) döner
    data = {}
    errors = {}

    # Metin alanları: en fazla uzunluk
    for field, label, max_length in (("name", "Name", 255),
                                     ("city", "City", 150),
                                     ("tz_timezone", "Time zone", 64)):
        data[field] = _clean(form, field)
        if data[field] and len(data[field]) > max_length:
            errors[field] = f"{label} can be at most {max_length} characters."
    if data["name"] is None:
        errors["name"] = "Name is required."

    # Kodlar: büyük harf ve rakam
    data["iata_code"] = _clean_code(form, "iata_code")
    if data["iata_code"] and not re.fullmatch(r"[A-Z0-9]{3}", data["iata_code"]):
        errors["iata_code"] = "IATA code must be 3 letters or digits."
    data["icao_code"] = _clean_code(form, "icao_code")
    if data["icao_code"] and not re.fullmatch(r"[A-Z0-9]{3,4}", data["icao_code"]):
        errors["icao_code"] = "ICAO code must be 3-4 letters or digits."

    # Sayılar: zorunluluk, tür ve aralık
    for field, label, convert, low, high, required in (
            ("latitude", "Latitude", float, -90, 90, True),
            ("longitude", "Longitude", float, -180, 180, True),
            ("altitude_ft", "Altitude", int, -1500, 30000, False),
            ("timezone", "UTC offset", float, -12, 14, False)):
        value = _clean(form, field)
        data[field] = None
        if value is None:
            if required:
                errors[field] = f"{label} is required."
            continue
        try:
            number = convert(value)
        except ValueError:
            kind = "a whole number" if convert is int else "a number"
            errors[field] = f"{label} must be {kind}."
            continue
        if low <= number <= high:
            data[field] = number
        else:
            errors[field] = f"{label} must be between {low} and {high}."

    # Açılır listeler: sadece listedeki değerler
    country = _clean(form, "country_id")
    data["country_id"] = _to_int(country)
    if country and data["country_id"] not in country_ids:
        errors["country_id"] = "Please choose a country from the list."
    data["dst"] = _clean(form, "dst")
    if data["dst"] and data["dst"] not in DST_CHOICES:
        errors["dst"] = "Please choose a DST code from the list."
    data["airport_type"] = _clean(form, "airport_type")
    if data["airport_type"] not in AIRPORT_TYPES:
        errors["airport_type"] = "Please choose a type from the list."

    return data, errors
