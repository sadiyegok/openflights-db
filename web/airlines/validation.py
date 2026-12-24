# Input validation helpers for Airlines module
# Author: Seyma Bozuntu

import re

IATA_RE = re.compile(r"^[A-Z0-9]{2,3}$")
ICAO_RE = re.compile(r"^[A-Z0-9]{3,5}$")


def _clean(form, key):
    val = (form.get(key) or "").strip()
    return val if val else None


def parse_filters(args):
    name = (args.get("name") or "").strip() or None
    country = (args.get("country") or "").strip() or None
    iata = (args.get("iata") or "").strip().upper() or None
    icao = (args.get("icao") or "").strip().upper() or None
    active = (args.get("active") or "").strip().upper() or None
    if active not in ("Y", "N"):
        active = None
    return {
        "name": name,
        "country": country,
        "iata": iata,
        "icao": icao,
        "active": active,
    }


def validate_airline(form, require_id=False):
    errors = {}
    data = {}

    if require_id:
        raw_id = _clean(form, "airline_id")
        if raw_id is None:
            data["airline_id"] = None  # Boş bırakılırsa otomatik atanacak
        else:
            try:
                aid = int(raw_id)
                if aid <= 0:
                    errors["airline_id"] = "Airline ID must be a positive integer."
                else:
                    data["airline_id"] = aid
            except ValueError:
                errors["airline_id"] = "Airline ID must be a valid integer."

    name = _clean(form, "name")
    if not name:
        errors["name"] = "Airline name is required."
    elif len(name) > 255:
        errors["name"] = "Airline name must be at most 255 characters."
    data["name"] = name

    alias = _clean(form, "alias")
    if alias and len(alias) > 255:
        errors["alias"] = "Alias must be at most 255 characters."
    data["alias"] = alias

    iata = _clean(form, "iata")
    if iata:
        iata = iata.upper()
        if not IATA_RE.match(iata):
            errors["iata"] = "IATA code must be 2–3 uppercase letters or digits."
    data["iata"] = iata

    icao = _clean(form, "icao")
    if icao:
        icao = icao.upper()
        if not ICAO_RE.match(icao):
            errors["icao"] = "ICAO code must be 3–5 uppercase letters or digits."
    data["icao"] = icao

    callsign = _clean(form, "callsign")
    if callsign and len(callsign) > 255:
        errors["callsign"] = "Callsign must be at most 255 characters."
    data["callsign"] = callsign

    raw_country_id = _clean(form, "country_id")
    if raw_country_id is None:
        data["country_id"] = None
    else:
        try:
            cid = int(raw_country_id)
            if cid <= 0:
                errors["country_id"] = "Please select a valid country."
            else:
                data["country_id"] = cid
        except ValueError:
            errors["country_id"] = "Please select a valid country."

    active = (_clean(form, "active") or "N").upper()
    if active not in ("Y", "N"):
        errors["active"] = "Active status must be Y or N."
    data["active"] = active

    return data, errors