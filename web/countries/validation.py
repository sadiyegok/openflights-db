# Author: Eren Suslu
import re


def _clean(source, field):
    # Boşlukları siler, boş değeri None yapar
    return source.get(field, "").strip() or None


def _clean_code(source, field):
    value = _clean(source, field)
    return value.upper() if value else None


def parse_filters(args):
    # Arama formundaki filtreleri okur
    return {
        "name": _clean(args, "name"),
        "iso_code": _clean_code(args, "iso_code"),
        "dafif_code": _clean_code(args, "dafif_code"),
    }


def validate_country(form):
    # (kaydedilecek değerler, {alan: hata mesajı}) döner
    data = {
        "name": _clean(form, "name"),
        "iso_code": _clean_code(form, "iso_code"),
        "dafif_code": _clean_code(form, "dafif_code"),
    }
    errors = {}
    if data["name"] is None:
        errors["name"] = "Name is required."
    elif len(data["name"]) > 100:
        errors["name"] = "Name can be at most 100 characters."
    for field, label in (("iso_code", "ISO code"), ("dafif_code", "DAFIF code")):
        if data[field] and not re.fullmatch(r"[A-Z]{2}", data[field]):
            errors[field] = f"{label} must be exactly 2 letters."
    return data, errors
