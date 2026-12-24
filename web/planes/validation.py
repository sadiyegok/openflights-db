# Author: Cansu Kurtulan
# Input validation for aircraft management.

import re


def clean_text(value):
    if value is None:
        return None

    value = str(value).strip()

    return value if value else None


def clean_code(value):
    value = clean_text(value)

    return value.upper() if value else None


def parse_filters(args):
    return {
        "name": clean_text(args.get("name")),
        "manufacturer": clean_text(args.get("manufacturer")),
        "iata_code": clean_code(args.get("iata_code")),
        "icao_code": clean_code(args.get("icao_code")),
    }


def validate_plane(form):
    errors = {}

    data = {
        "name": clean_text(form.get("name")),
        "manufacturer": clean_text(form.get("manufacturer")),
        "iata_code": clean_code(form.get("iata_code")),
        "icao_code": clean_code(form.get("icao_code")),
    }

    if not data["name"]:
        errors["name"] = "Aircraft name is required."

    elif len(data["name"]) > 255:
        errors["name"] = "Name cannot exceed 255 characters."

    if data["manufacturer"] and len(data["manufacturer"]) > 150:
        errors["manufacturer"] = (
            "Manufacturer cannot exceed 150 characters."
        )

    if data["iata_code"]:
        if not re.fullmatch(r"[A-Z0-9]{3}", data["iata_code"]):
            errors["iata_code"] = (
                "IATA code must contain exactly 3 letters or digits."
            )

    if data["icao_code"]:
        if not re.fullmatch(r"[A-Z0-9]{2,4}", data["icao_code"]):
            errors["icao_code"] = (
                "ICAO code must contain 2 to 4 letters or digits."
            )

    return data, errors
