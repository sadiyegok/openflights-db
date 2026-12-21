from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from mysql.connector import IntegrityError

from web.airports import queries
from web.airports.validation import (AIRPORT_TYPES, DST_CHOICES, parse_filters,
                                     validate_airport)
from web.db import get_cursor

bp = Blueprint("airports", __name__, url_prefix="/airports", template_folder="templates")

# Bir sayfada gösterilecek satır sayısı
PER_PAGE = 50


# ---------- Yardımcılar ----------

def _find_or_404(airport_id):
    # Havalimanını veritabanından getirir, yoksa 404
    with get_cursor() as cur:
        cur.execute(queries.GET_AIRPORT, (airport_id,))
        airport = cur.fetchone()
    if airport is None:
        abort(404)
    return airport


def _list_countries():
    # Açılır liste için ülkeleri getirir
    with get_cursor() as cur:
        cur.execute(queries.LIST_COUNTRIES)
        return cur.fetchall()


def _check_codes(data, errors):
    # IATA / ICAO kodu başka havalimanında var mı kontrol eder
    with get_cursor() as cur:
        cur.execute(queries.FIND_CODE_CONFLICTS,
                    (data["iata_code"], data["icao_code"], None, None))
        for other in cur.fetchall():
            if data["iata_code"] and other["iata_code"] == data["iata_code"]:
                errors["iata_code"] = f"This IATA code is already used by {other['name']}."
            if data["icao_code"] and other["icao_code"] == data["icao_code"]:
                errors["icao_code"] = f"This ICAO code is already used by {other['name']}."


def _render_form(form, errors, countries, airport=None):
    # Ekleme / düzenleme formunu gösterir
    return render_template("airports/form.html", form=form, errors=errors, airport=airport,
                           countries=countries, dst_choices=DST_CHOICES,
                           airport_types=AIRPORT_TYPES)


# ---------- READ ----------

@bp.get("/")
def list_airports():
    # Filtreli ve sayfalı havalimanı listesi
    filters = parse_filters(request.args)

    # Her filtre sorguya iki kez verilir: "%s IS NULL OR kolon = %s"
    params = []
    for field in ("name", "city", "country_id", "iata_code", "icao_code"):
        params += [filters[field], filters[field]]

    with get_cursor() as cur:
        cur.execute(queries.COUNT_AIRPORTS, params)
        total = cur.fetchone()["total_airports"]

        # Sayfa numarasını 1 ile son sayfa arasında tutar
        total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
        page = min(max(request.args.get("page", 1, type=int), 1), total_pages)

        cur.execute(queries.SEARCH_AIRPORTS, params + [PER_PAGE, (page - 1) * PER_PAGE])
        airports = cur.fetchall()

    # Sayfa linklerinde korunacak filtreler
    link_args = {k: v for k, v in filters.items() if v is not None}
    return render_template("airports/list.html", airports=airports, total=total,
                           page=page, total_pages=total_pages, filters=filters,
                           link_args=link_args, countries=_list_countries())


@bp.get("/<int:airport_id>")
def detail(airport_id):
    # Havalimanı detay sayfası
    return render_template("airports/detail.html", airport=_find_or_404(airport_id))


# ---------- CREATE ----------

@bp.get("/new")
def new_airport():
    # Boş ekleme formu
    return _render_form({}, {}, _list_countries())


@bp.post("/new")
def create_airport():
    # Formu kontrol eder ve yeni havalimanını kaydeder
    countries = _list_countries()
    data, errors = validate_airport(request.form, {c["country_id"] for c in countries})
    _check_codes(data, errors)
    if errors:
        return _render_form(request.form, errors, countries), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.NEXT_AIRPORT_ID)
            new_id = cur.fetchone()["next_airport_id"]
            cur.execute(queries.INSERT_AIRPORT, (
                new_id, data["country_id"], data["name"], data["city"],
                data["iata_code"], data["icao_code"], data["latitude"], data["longitude"],
                data["altitude_ft"], data["timezone"], data["dst"],
                data["tz_timezone"], data["airport_type"], "User"))
    except IntegrityError:
        # Veritabanı kuralı kaydı reddetti
        errors["_form"] = "The database did not accept this airport. Please check the values."
        return _render_form(request.form, errors, countries), 400

    flash(f"{data['name']} was added.", "success")
    return redirect(url_for("airports.detail", airport_id=new_id))


# ---------- UPDATE ----------

@bp.get("/<int:airport_id>/edit")
def edit_airport(airport_id):
    # Dolu düzenleme formu
    airport = _find_or_404(airport_id)
    form = {k: "" if v is None else str(v) for k, v in airport.items()}
    return _render_form(form, {}, _list_countries(), airport)
