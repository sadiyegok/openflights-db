# Author: Barış İncekarasulu
import mysql.connector
from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, url_for)
from mysql.connector import errorcode

from web.airports import queries
from web.airports.validation import (AIRPORT_TYPES, DST_CHOICES, parse_filters,
                                     validate_airport)
from web.db import get_cursor

bp = Blueprint("airports", __name__, url_prefix="/airports", template_folder="templates")

# Bir sayfada gösterilecek satır sayısı
PER_PAGE = 50

# İstatistik sayfasında gösterilecek ülke sayısı
TOP_BUSIEST = 20

# Veritabanı kuralı -> kullanıcıya gösterilecek mesaj
CONSTRAINT_MESSAGES = {
    "uq_airport_iata": "This IATA code is already used by another airport.",
    "uq_airport_icao": "This ICAO code is already used by another airport.",
    "chk_airport_name": "Name cannot be empty.",
    "chk_airport_iata": "IATA code must be 3 letters or digits.",
    "chk_airport_icao": "ICAO code must be 3-4 letters or digits.",
    "chk_airport_latitude": "Latitude must be between -90 and 90.",
    "chk_airport_longitude": "Longitude must be between -180 and 180.",
    "chk_airport_altitude": "Altitude must be between -1500 and 30000.",
    "chk_time_zone_offset": "UTC offset must be between -12 and 14.",
    "chk_airport_dst": "Please choose a DST code from the list.",
    "chk_airport_type": "Please choose a type from the list.",
    "chk_airport_source": "The data source is not valid.",
    "fk_airport_country": "The selected country does not exist.",
}


# ---------- Yardımcılar ----------

def _db_error_message(err):
    # MySQL hatasını anlaşılır mesaja çevirir
    if err.errno == errorcode.ER_ROW_IS_REFERENCED_2:
        return "This airport is used by routes, so it cannot be deleted."
    if err.errno == errorcode.CR_CONN_HOST_ERROR:
        return "The database cannot be reached. Please check that MySQL is running."
    for constraint, message in CONSTRAINT_MESSAGES.items():
        if constraint in str(err):
            return message
    return "The database could not complete this action. Please try again."


@bp.errorhandler(mysql.connector.Error)
def handle_db_error(err):
    # Yakalanmayan veritabanı hatasını terminale yazar, hata sayfası gösterir
    current_app.logger.error("Database error: %s", err)
    return render_template("airports/error.html", message=_db_error_message(err)), 500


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


def _check_codes(data, errors, own_id=None):
    # IATA / ICAO kodu başka havalimanında var mı kontrol eder (own_id = düzenlenen kayıt)
    with get_cursor() as cur:
        cur.execute(queries.FIND_CODE_CONFLICTS,
                    (data["iata_code"], data["icao_code"], own_id, own_id))
        for other in cur.fetchall():
            if data["iata_code"] and other["iata_code"] == data["iata_code"]:
                errors["iata_code"] = f"This IATA code is already used by {other['name']}."
            if data["icao_code"] and other["icao_code"] == data["icao_code"]:
                errors["icao_code"] = f"This ICAO code is already used by {other['name']}."


def _time_zone_id(cur, data):
    # Saat diliminin id'sini verir, tabloda yoksa ekler
    values = (data["tz_timezone"], data["timezone"])
    if values == (None, None):
        return None
    cur.execute(queries.FIND_TIME_ZONE, values)
    rows = cur.fetchall()
    if rows:
        return rows[0]["time_zone_id"]
    cur.execute(queries.INSERT_TIME_ZONE, values)
    return cur.lastrowid


def _location_changed(airport, data):
    # Yeni koordinat kayıttakinden farklı mı bakar (tabloda 6 basamak tutulur)
    return any(round(data[field], 6) != float(airport[field])
               for field in ("latitude", "longitude"))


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
    # Havalimanı detay sayfası: bilgiler, rota sayıları, gidilen yerler, havayolları, uçaklar
    airport = _find_or_404(airport_id)
    with get_cursor() as cur:
        cur.execute(queries.COUNT_DEPARTURES, (airport_id,))
        departures = cur.fetchone()
        cur.execute(queries.LIST_DESTINATIONS, (airport_id,))
        destinations = cur.fetchall()
        cur.execute(queries.LIST_AIRLINES, (airport_id,))
        airlines = cur.fetchall()
        cur.execute(queries.LIST_PLANES, (airport_id,))
        planes = cur.fetchall()
    return render_template("airports/detail.html", airport=airport, departures=departures,
                           destinations=destinations, airlines=airlines, planes=planes)


@bp.get("/stats")
def stats():
    # İstatistik sayfası
    with get_cursor() as cur:
        cur.execute(queries.STATS_NO_ROUTES)
        coverage = cur.fetchone()
        cur.execute(queries.STATS_HIGHEST)
        highest = cur.fetchall()
        cur.execute(queries.STATS_BY_DST)
        by_dst = cur.fetchall()
        cur.execute(queries.STATS_BUSIEST_BY_COUNTRY, (TOP_BUSIEST,))
        busiest = cur.fetchall()
        cur.execute(queries.STATS_MOST_COUNTRIES)
        most_countries = cur.fetchall()
    return render_template("airports/stats.html", coverage=coverage, highest=highest,
                           by_dst=by_dst, busiest=busiest, most_countries=most_countries,
                           dst_choices=DST_CHOICES)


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
                data["altitude_ft"], _time_zone_id(cur, data), data["dst"],
                data["airport_type"], "User"))
    except mysql.connector.Error as err:
        # Veritabanı kaydı reddetti
        errors["_form"] = _db_error_message(err)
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


@bp.post("/<int:airport_id>/edit")
def update_airport(airport_id):
    # Formu kontrol eder ve değişiklikleri kaydeder
    airport = _find_or_404(airport_id)
    countries = _list_countries()
    data, errors = validate_airport(request.form, {c["country_id"] for c in countries})
    _check_codes(data, errors, airport_id)
    if errors:
        return _render_form(request.form, errors, countries, airport), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.UPDATE_AIRPORT, (
                data["country_id"], data["name"], data["city"],
                data["iata_code"], data["icao_code"], data["latitude"], data["longitude"],
                data["altitude_ft"], _time_zone_id(cur, data), data["dst"],
                data["airport_type"], airport["data_source"],
                airport_id))
            # Konum değiştiyse rotaların mesafesini ve süresini de günceller
            if _location_changed(airport, data):
                cur.execute(queries.UPDATE_ROUTE_DISTANCES, (airport_id, airport_id))
                cur.execute(queries.UPDATE_ROUTE_DURATIONS, (airport_id, airport_id))
    except mysql.connector.Error as err:
        # Veritabanı değişikliği reddetti
        errors["_form"] = _db_error_message(err)
        return _render_form(request.form, errors, countries, airport), 400

    flash(f"{data['name']} was updated.", "success")
    return redirect(url_for("airports.detail", airport_id=airport_id))


# ---------- DELETE ----------

@bp.post("/<int:airport_id>/delete")
def delete_airport(airport_id):
    # Rotası yoksa havalimanını siler
    airport = _find_or_404(airport_id)
    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.COUNT_ROUTES_FOR_AIRPORT, (airport_id, airport_id))
            route_count = cur.fetchone()["route_count"]
            if route_count == 0:
                cur.execute(queries.DELETE_AIRPORT, (airport_id,))
    except mysql.connector.Error as err:
        # Veritabanı silmeyi reddetti
        flash(_db_error_message(err), "error")
        return redirect(url_for("airports.detail", airport_id=airport_id))

    if route_count:
        flash(f"{airport['name']} cannot be deleted: used by {route_count} route(s).", "error")
        return redirect(url_for("airports.detail", airport_id=airport_id))

    flash(f"{airport['name']} was deleted.", "success")
    return redirect(url_for("airports.list_airports"))
