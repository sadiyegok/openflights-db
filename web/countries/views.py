# Author: Eren Suslu
import mysql.connector
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)
from mysql.connector import errorcode

from web.countries import queries
from web.countries.validation import parse_filters, validate_country
from web.db import get_cursor

bp = Blueprint("countries", __name__, url_prefix="/countries", template_folder="templates")

PER_PAGE = 50       # Bir sayfadaki satır sayısı
MIN_AIRPORTS = 5    # İstatistikte HAVING sınırı
TOP_COUNTRIES = 20


# ---------- Yardımcılar ----------

def _db_error_message(err):
    # MySQL hatasını anlaşılır mesaja çevirir
    if err.errno == errorcode.ER_DUP_ENTRY:
        return "A country with this name or ISO code already exists."
    return "The database could not complete this action. Please try again."


def _find_or_404(country_id):
    with get_cursor() as cur:
        cur.execute(queries.GET_COUNTRY, (country_id,))
        country = cur.fetchone()
    if country is None:
        abort(404)
    return country


def _usage(cur, country_id):
    # Ülkeyi kullanan havalimanı ve havayolu sayıları
    cur.execute(queries.COUNT_USAGE, (country_id, country_id))
    return cur.fetchone()


def _check_duplicates(data, errors, own_id=None):
    with get_cursor() as cur:
        cur.execute(queries.FIND_CONFLICTS,
                    (data["name"], data["iso_code"], own_id, own_id))
        for other in cur.fetchall():
            if data["name"] and other["name"].lower() == data["name"].lower():
                errors["name"] = "This country name already exists."
            if data["iso_code"] and other["iso_code"] == data["iso_code"]:
                errors["iso_code"] = f"This ISO code is already used by {other['name']}."


def _render_form(form, errors, country=None):
    return render_template("countries/form.html", form=form, errors=errors, country=country)


# ---------- READ ----------

@bp.get("/")
def list_countries():
    filters = parse_filters(request.args)
    # Her filtre sorguya iki kez verilir: "%s IS NULL OR kolon = %s"
    params = []
    for field in ("name", "iso_code", "dafif_code"):
        params += [filters[field], filters[field]]

    with get_cursor() as cur:
        cur.execute(queries.COUNT_COUNTRIES, params)
        total = cur.fetchone()["total"]
        total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
        page = min(max(request.args.get("page", 1, type=int), 1), total_pages)
        cur.execute(queries.SEARCH_COUNTRIES, params + [PER_PAGE, (page - 1) * PER_PAGE])
        countries = cur.fetchall()

    link_args = {k: v for k, v in filters.items() if v is not None}
    return render_template("countries/list.html", countries=countries, total=total,
                           page=page, total_pages=total_pages, filters=filters,
                           link_args=link_args)


@bp.get("/<int:country_id>")
def detail(country_id):
    country = _find_or_404(country_id)
    with get_cursor() as cur:
        usage = _usage(cur, country_id)
    return render_template("countries/detail.html", country=country, usage=usage)


@bp.get("/stats")
def stats():
    with get_cursor() as cur:
        cur.execute(queries.STATS_ROUTES_BY_COUNTRY, (MIN_AIRPORTS, TOP_COUNTRIES))
        rows = cur.fetchall()
    return render_template("countries/stats.html", rows=rows, min_airports=MIN_AIRPORTS)


# ---------- CREATE ----------

@bp.get("/new")
def new_country():
    return _render_form({}, {})


@bp.post("/new")
def create_country():
    data, errors = validate_country(request.form)
    _check_duplicates(data, errors)
    if errors:
        return _render_form(request.form, errors), 400
    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.INSERT_COUNTRY,
                        (data["name"], data["iso_code"], data["dafif_code"]))
            new_id = cur.lastrowid
    except mysql.connector.Error as err:
        return _render_form(request.form, {"_form": _db_error_message(err)}), 400
    flash(f"{data['name']} was added.", "success")
    return redirect(url_for("countries.detail", country_id=new_id))


# ---------- UPDATE ----------

@bp.get("/<int:country_id>/edit")
def edit_country(country_id):
    country = _find_or_404(country_id)
    form = {k: "" if v is None else str(v) for k, v in country.items()}
    return _render_form(form, {}, country)


@bp.post("/<int:country_id>/edit")
def update_country(country_id):
    country = _find_or_404(country_id)
    data, errors = validate_country(request.form)
    _check_duplicates(data, errors, country_id)
    if errors:
        return _render_form(request.form, errors, country), 400
    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.UPDATE_COUNTRY,
                        (data["name"], data["iso_code"], data["dafif_code"], country_id))
    except mysql.connector.Error as err:
        return _render_form(request.form, {"_form": _db_error_message(err)}, country), 400
    flash(f"{data['name']} was updated.", "success")
    return redirect(url_for("countries.detail", country_id=country_id))


# ---------- DELETE ----------

@bp.post("/<int:country_id>/delete")
def delete_country(country_id):
    # Havalimanı veya havayolu bağlıysa silmez (yoksa country_id'leri NULL olurdu)
    country = _find_or_404(country_id)
    try:
        with get_cursor(commit=True) as cur:
            usage = _usage(cur, country_id)
            in_use = usage["airport_count"] or usage["airline_count"]
            if not in_use:
                cur.execute(queries.DELETE_COUNTRY, (country_id,))
    except mysql.connector.Error as err:
        flash(_db_error_message(err), "error")
        return redirect(url_for("countries.detail", country_id=country_id))
    if in_use:
        flash(f"{country['name']} cannot be deleted: used by {usage['airport_count']} "
              f"airport(s) and {usage['airline_count']} airline(s).", "error")
        return redirect(url_for("countries.detail", country_id=country_id))
    flash(f"{country['name']} was deleted.", "success")
    return redirect(url_for("countries.list_countries"))
