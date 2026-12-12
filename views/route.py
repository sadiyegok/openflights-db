# =========================================
# ROUTE PAGES (Flask blueprint)
# Author: Sadiye Gok
# List + search, detail and delete pages for the route table.
# =========================================
import re

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from db import get_db

route_bp = Blueprint("route", __name__, url_prefix="/routes", template_folder="../templates")

PAGE_SIZE = 25
STATUSES = ("active", "seasonal", "suspended")
IATA_PATTERN = re.compile(r"^[A-Z]{3}$")


def read_filters():
    # Read the search form and check every value.
    args = request.args
    filters = {"source": None, "dest": None, "airline": None, "stops": None, "status": None}

    for field, label in (("source", "Departure"), ("dest", "Arrival")):
        value = args.get(field, "").strip().upper()
        if value:
            if IATA_PATTERN.match(value):
                filters[field] = value
            else:
                flash(f"{label} code must be 3 letters (for example ESB).", "warning")

    airline = args.get("airline", "").strip()
    if airline:
        if airline.isdigit():
            filters["airline"] = int(airline)
        else:
            flash("Please choose an airline from the list.", "warning")

    stops = args.get("stops", "")
    if stops in ("0", "1"):
        filters["stops"] = int(stops)

    status = args.get("status", "")
    if status in STATUSES:
        filters["status"] = status

    return filters


@route_bp.route("/")
def list_routes():
    filters = read_filters()

    page = request.args.get("page", "1")
    page = int(page) if page.isdigit() and int(page) > 0 else 1

    # each filter value is given two times: "%s IS NULL OR column = %s"
    where_params = []
    for key in ("source", "dest", "airline", "stops", "status"):
        where_params += [filters[key], filters[key]]

    where_sql = """
        WHERE (%s IS NULL OR src.iata_code = %s)
          AND (%s IS NULL OR dst.iata_code = %s)
          AND (%s IS NULL OR r.airline_id = %s)
          AND (%s IS NULL OR r.stops = %s)
          AND (%s IS NULL OR r.status = %s)
    """

    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT COUNT(*) AS total
            FROM route r
            JOIN airport src ON r.source_airport_id = src.airport_id
            JOIN airport dst ON r.dest_airport_id   = dst.airport_id
        """ + where_sql, where_params)
        total = cur.fetchone()["total"]

        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(page, total_pages)

        cur.execute("""
            SELECT r.route_id,
                   al.name       AS airline_name,
                   src.iata_code AS source_iata,
                   src.city      AS source_city,
                   dst.iata_code AS dest_iata,
                   dst.city      AS dest_city,
                   r.codeshare, r.stops, r.distance_km, r.est_duration_min, r.status
            FROM route r
            LEFT JOIN airlines al ON r.airline_id = al.airline_id
            JOIN airport src     ON r.source_airport_id = src.airport_id
            JOIN airport dst     ON r.dest_airport_id   = dst.airport_id
        """ + where_sql + """
            ORDER BY r.route_id
            LIMIT %s OFFSET %s
        """, where_params + [PAGE_SIZE, (page - 1) * PAGE_SIZE])
        routes = cur.fetchall()

        # airlines that have at least one route (for the dropdown)
        cur.execute("""
            SELECT DISTINCT al.airline_id, al.name
            FROM airlines al
            JOIN route r ON r.airline_id = al.airline_id
            ORDER BY al.name
        """)
        airlines = cur.fetchall()
    finally:
        conn.close()

    # values to keep in the page links (so the filters stay when changing page)
    link_args = {k: v for k, v in filters.items() if v is not None}

    return render_template("route/list.html", routes=routes, airlines=airlines,
                           filters=filters, statuses=STATUSES, total=total,
                           page=page, total_pages=total_pages, link_args=link_args)


@route_bp.route("/<int:route_id>")
def route_detail(route_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT r.route_id, r.airline_id, al.name AS airline_name,
                   r.source_airport_id, src.name AS source_airport,
                   src.iata_code AS source_iata, src.city AS source_city,
                   r.dest_airport_id, dst.name AS dest_airport,
                   dst.iata_code AS dest_iata, dst.city AS dest_city,
                   r.codeshare, r.stops, r.distance_km, r.est_duration_min, r.status
            FROM route r
            LEFT JOIN airlines al ON r.airline_id = al.airline_id
            JOIN airport src     ON r.source_airport_id = src.airport_id
            JOIN airport dst     ON r.dest_airport_id   = dst.airport_id
            WHERE r.route_id = %s
        """, (route_id,))
        route = cur.fetchone()
    finally:
        conn.close()

    if route is None:
        abort(404)
    return render_template("route/detail.html", route=route)


# DELETE only with POST (a normal link cannot delete anything by accident)
@route_bp.route("/<int:route_id>/delete", methods=["POST"])
def delete_route(route_id):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM route WHERE route_id = %s", (route_id,))
        conn.commit()
        deleted = cur.rowcount
    finally:
        conn.close()

    if deleted:
        flash(f"Route #{route_id} was deleted.", "success")
    else:
        flash(f"Route #{route_id} was not found.", "warning")
    return redirect(url_for("route.list_routes"))