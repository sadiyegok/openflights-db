# Airlines module: list, search, detail, create, edit, delete and statistics
# Author: Seyma Bozuntu

import math
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from mysql.connector import errorcode

from web.airlines import queries
from web.airlines.validation import parse_filters, validate_airline
from web.db import get_cursor

bp = Blueprint("airlines", __name__, url_prefix="/airlines", template_folder="templates")

PER_PAGE = 50
TOP_COUNTRIES = 15
TOP_ROUTES = 15

CONSTRAINT_MESSAGES = {
    "PRIMARY": "This Airline ID already exists. Please choose another ID.",
    "fk_airlines_country": "Selected country does not exist.",
    "chk_airline_name": "Airline name cannot be empty.",
    "chk_airline_active": "Active status must be Y or N.",
}


def _db_error_message(err):
    if err.errno == errorcode.ER_DUP_ENTRY:
        return "This Airline ID already exists. Please choose another ID."
    if err.errno == errorcode.ER_NO_REFERENCED_ROW_2:
        return "Selected country does not exist."
    if err.errno == errorcode.ER_ROW_IS_REFERENCED_2:
        return "This airline is used by existing routes, so it cannot be deleted."
    if err.errno == errorcode.CR_CONN_HOST_ERROR:
        return "The database cannot be reached. Please check that MySQL is running."
    for constraint, message in CONSTRAINT_MESSAGES.items():
        if constraint in str(err):
            return message
    return "The database could not complete this action. Please try again."


def _filter_params(filters):
    return (
        filters["name"], filters["name"],
        filters["country"], filters["country"],
        filters["iata"], filters["iata"],
        filters["icao"], filters["icao"],
        filters["active"], filters["active"],
    )


def _find_or_404(airline_id):
    with get_cursor() as cur:
        cur.execute(queries.GET_AIRLINE, (airline_id,))
        airline = cur.fetchone()
    if airline is None:
        abort(404)
    return airline


def _get_countries():
    with get_cursor() as cur:
        cur.execute(queries.LIST_COUNTRIES)
        return cur.fetchall()


@bp.get("/")
def list_airlines():
    filters = parse_filters(request.args)
    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    params = _filter_params(filters)
    offset = (page - 1) * PER_PAGE

    with get_cursor() as cur:
        cur.execute(queries.COUNT_AIRLINES, params)
        total = cur.fetchone()["total"]

        cur.execute(queries.LIST_AIRLINES, params + (PER_PAGE, offset))
        airlines = cur.fetchall()

        cur.execute(queries.LIST_COUNTRIES)
        countries = [row["country"] for row in cur.fetchall()]

    total_pages = max(1, math.ceil(total / PER_PAGE))
    return render_template(
        "airlines/list.html",
        airlines=airlines,
        countries=countries,
        filters=filters,
        total=total,
        page=page,
        total_pages=total_pages,
    )


@bp.get("/<int:airline_id>")
def detail(airline_id):
    airline = _find_or_404(airline_id)
    top_airports = []
    with get_cursor() as cur:
        try:
            cur.execute(queries.AIRLINE_TOP_DEPARTURE_AIRPORTS, (airline_id, 10))
            top_airports = cur.fetchall()
        except mysql.connector.Error:
            top_airports = []
    return render_template(
        "airlines/detail.html",
        airline=airline,
        top_airports=top_airports,
    )


@bp.get("/new")
def new_airline():
    return render_template(
        "airlines/form.html",
        airline=None,
        countries=_get_countries(),
        form={"active": "Y"},
        errors={},
    )


@bp.post("/new")
def create_airline():
    data, errors = validate_airline(request.form, require_id=True)
    if errors:
        return render_template(
            "airlines/form.html",
            airline=None,
            countries=_get_countries(),
            form=request.form,
            errors=errors,
        ), 400

    try:
        with get_cursor(commit=True) as cur:
            if data["airline_id"] is None:
                cur.execute(queries.NEXT_AIRLINE_ID)
                airline_id = cur.fetchone()["next_id"]
            else:
                airline_id = data["airline_id"]

            cur.execute(
                queries.INSERT_AIRLINE,
                (
                    airline_id,
                    data["name"],
                    data["alias"],
                    data["iata"],
                    data["icao"],
                    data["callsign"],
                    data["country_id"],
                    data["active"],
                ),
            )
    except mysql.connector.Error as err:
        return render_template(
            "airlines/form.html",
            airline=None,
            countries=_get_countries(),
            form=request.form,
            errors={"_form": _db_error_message(err)},
        ), 400

    flash(f"Airline '{data['name']}' (ID {airline_id}) added.", "success")
    return redirect(url_for("airlines.detail", airline_id=airline_id))


@bp.get("/<int:airline_id>/edit")
def edit_airline(airline_id):
    airline = _find_or_404(airline_id)
    form_data = {k: ("" if v is None else str(v)) for k, v in airline.items()}
    return render_template(
        "airlines/form.html",
        airline=airline,
        countries=_get_countries(),
        form=form_data,
        errors={},
    )


@bp.post("/<int:airline_id>/edit")
def update_airline(airline_id):
    airline = _find_or_404(airline_id)
    data, errors = validate_airline(request.form, require_id=False)
    if errors:
        return render_template(
            "airlines/form.html",
            airline=airline,
            countries=_get_countries(),
            form=request.form,
            errors=errors,
        ), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.UPDATE_AIRLINE,
                (
                    data["name"],
                    data["alias"],
                    data["iata"],
                    data["icao"],
                    data["callsign"],
                    data["country_id"],
                    data["active"],
                    airline_id,
                ),
            )
    except mysql.connector.Error as err:
        return render_template(
            "airlines/form.html",
            airline=airline,
            countries=_get_countries(),
            form=request.form,
            errors={"_form": _db_error_message(err)},
        ), 400

    flash(f"Airline '{data['name']}' updated.", "success")
    return redirect(url_for("airlines.detail", airline_id=airline_id))


@bp.post("/<int:airline_id>/delete")
def delete_airline(airline_id):
    airline = _find_or_404(airline_id)
    try:
        with get_cursor(commit=True) as cur:
            cur.execute(queries.DELETE_AIRLINE, (airline_id,))
    except mysql.connector.Error as err:
        flash(_db_error_message(err), "error")
        return redirect(url_for("airlines.detail", airline_id=airline_id))

    flash(f"Airline '{airline['name']}' deleted.", "success")
    return redirect(url_for("airlines.list_airlines"))


@bp.get("/stats")
def stats():
    top_routes = []
    top_countries_served = []
    with get_cursor() as cur:
        cur.execute(queries.STATS_SUMMARY)
        summary = cur.fetchone()

        cur.execute(queries.STATS_BY_COUNTRY, (TOP_COUNTRIES,))
        by_country = cur.fetchall()

        try:
            cur.execute(queries.STATS_TOP_ROUTES, (TOP_ROUTES,))
            top_routes = cur.fetchall()
        except mysql.connector.Error:
            top_routes = []

        try:
            cur.execute(queries.STATS_TOP_COUNTRIES_SERVED, (TOP_ROUTES,))
            top_countries_served = cur.fetchall()
        except mysql.connector.Error:
            top_countries_served = []

    return render_template(
        "airlines/stats.html",
        summary=summary,
        by_country=by_country,
        top_routes=top_routes,
        top_countries_served=top_countries_served,
    )

@bp.errorhandler(404)
def not_found(_err):
    return render_template(
        "airlines/error.html",
        message="The requested airline could not be found.",
    ), 404


@bp.errorhandler(mysql.connector.Error)
def db_error(err):
    return render_template(
        "airlines/error.html",
        message=_db_error_message(err),
    ), 500