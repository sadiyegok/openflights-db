# Routes module: list + search, detail, add, edit and delete pages for the route table
# Author: Sadiye Gok
import math
import re

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from mysql.connector import IntegrityError

from web.db import get_cursor
from web.routes import queries

bp = Blueprint("routes", __name__, url_prefix="/routes", template_folder="templates")

# Rows on one list page
PER_PAGE = 25
STATUSES = ("active", "seasonal", "suspended")
STOP_CHOICES = (0, 1, 2)
NOTES_MAX = 500
IATA_PATTERN = re.compile(r"^[A-Z]{3}$")


# ---------- helpers ----------

def haversine_km(lat1, lon1, lat2, lon2):
    # Distance between two points on the earth (Haversine formula)
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    a = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def estimate_duration_min(distance_km):
    # About 800 km/h + 30 minutes for take-off and landing
    return round(distance_km / 800 * 60) + 30


def _find_or_404(route_id):
    # Gets the route from the database, or shows 404
    with get_cursor() as cur:
        cur.execute(queries.GET_ROUTE, (route_id,))
        route = cur.fetchone()
    if route is None:
        abort(404)
    return route


def _read_filters():
    # Reads and checks the search form. A wrong value is not used; the user gets a message.
    args = request.args
    filters = {"source": None, "dest": None, "airline": None, "stops": None, "status": None}

    for field, label in (("source", "Departure"), ("dest", "Arrival")):
        value = args.get(field, "").strip().upper()
        if value:
            if IATA_PATTERN.match(value):
                filters[field] = value
            else:
                flash(f"{label} code must be 3 letters (for example ESB).", "error")

    airline = args.get("airline", "").strip()
    if airline:
        if airline.isdigit():
            filters["airline"] = int(airline)
        else:
            flash("Please choose an airline from the list.", "error")

    stops = args.get("stops", "")
    if stops.isdigit() and int(stops) in STOP_CHOICES:
        filters["stops"] = int(stops)

    status = args.get("status", "")
    if status in STATUSES:
        filters["status"] = status

    return filters


def _airlines_for_form(current_airline_id=None):
    with get_cursor() as cur:
        cur.execute(queries.AIRLINES_FOR_FORM, (current_airline_id,))
        return cur.fetchall()


def _read_form(route_id=0):
    # Reads and checks the add/edit form.
    # Returns (values, errors, data): values = what the user typed (to show the form again),
    # errors = {field: message}, data = ready values for the SQL query.
    form = request.form
    values = {
        "source_iata": form.get("source_iata", "").strip().upper(),
        "dest_iata": form.get("dest_iata", "").strip().upper(),
        "airline_id": form.get("airline_id", "").strip(),
        "stops": form.get("stops", "0"),
        "codeshare": form.get("codeshare") == "on",
        "status": form.get("status", "active"),
        "notes": form.get("notes", "").strip(),
    }
    errors = {}

    with get_cursor() as cur:
        # departure and arrival: 3 letters and must exist in the airport table
        airports = {}
        for field, label in (("source_iata", "Departure"), ("dest_iata", "Arrival")):
            code = values[field]
            if not code:
                errors[field] = f"{label} airport is required."
            elif not IATA_PATTERN.match(code):
                errors[field] = "Use a 3-letter IATA code (for example ESB)."
            else:
                cur.execute(queries.GET_AIRPORT_BY_IATA, (code,))
                airport = cur.fetchone()
                if airport is None:
                    errors[field] = f"No airport with the code {code}."
                else:
                    airports[field] = airport

        if not errors and values["source_iata"] == values["dest_iata"]:
            errors["dest_iata"] = "Arrival must be different from departure."

        # airline: empty (no airline) or an existing airline id
        airline_id = None
        if values["airline_id"]:
            if values["airline_id"].isdigit():
                airline_id = int(values["airline_id"])
                cur.execute(queries.AIRLINE_EXISTS, (airline_id,))
                if cur.fetchone()["n"] == 0:
                    errors["airline_id"] = "Please choose an airline from the list."
            else:
                errors["airline_id"] = "Please choose an airline from the list."

        # stops, status, notes: only allowed values
        if not (values["stops"].isdigit() and int(values["stops"]) in STOP_CHOICES):
            errors["stops"] = "Choose the number of stops."
        if values["status"] not in STATUSES:
            errors["status"] = "Choose a status from the list."
        if len(values["notes"]) > NOTES_MAX:
            errors["notes"] = f"Notes can be at most {NOTES_MAX} characters."

        # the same route cannot be added twice
        if not errors:
            source_id = airports["source_iata"]["airport_id"]
            dest_id = airports["dest_iata"]["airport_id"]
            cur.execute(queries.SAME_ROUTE_COUNT, (airline_id, source_id, dest_id, route_id))
            if cur.fetchone()["n"] > 0:
                errors["dest_iata"] = "This airline already has a route between these airports."

    if errors:
        return values, errors, None

    # distance and time are calculated, not typed by the user
    src, dst = airports["source_iata"], airports["dest_iata"]
    distance_km = round(haversine_km(float(src["latitude"]), float(src["longitude"]),
                                     float(dst["latitude"]), float(dst["longitude"])))
    est_duration_min = estimate_duration_min(distance_km) if distance_km > 0 else None
    if distance_km <= 0:
        distance_km = None

    data = (airline_id, src["airport_id"], dst["airport_id"], values["codeshare"],
            int(values["stops"]), distance_km, est_duration_min, values["status"],
            values["notes"] or None)
    return values, errors, data


# ---------- READ ----------

@bp.get("/")
def list_routes():
    filters = _read_filters()
    page = request.args.get("page", "1")
    page = int(page) if page.isdigit() and int(page) > 0 else 1

    # each filter value is given two times: "%s IS NULL OR column = %s"
    params = []
    for key in ("source", "dest", "airline", "stops", "status"):
        params += [filters[key], filters[key]]

    with get_cursor() as cur:
        cur.execute(queries.COUNT_ROUTES, params)
        total = cur.fetchone()["total"]
        total_pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
        page = min(page, total_pages)

        cur.execute(queries.LIST_ROUTES, params + [PER_PAGE, (page - 1) * PER_PAGE])
        routes = cur.fetchall()

        cur.execute(queries.AIRLINES_WITH_ROUTES)
        airlines = cur.fetchall()

    # filters to keep in the page links
    link_args = {k: v for k, v in filters.items() if v is not None}
    return render_template("routes/list.html", routes=routes, airlines=airlines,
                           filters=filters, statuses=STATUSES, stop_choices=STOP_CHOICES,
                           total=total, page=page, total_pages=total_pages, link_args=link_args)


@bp.get("/<int:route_id>")
def detail(route_id):
    route = _find_or_404(route_id)
    with get_cursor() as cur:
        cur.execute(queries.PLANES_OF_ROUTE, (route_id,))
        planes = cur.fetchall()
    return render_template("routes/detail.html", route=route, planes=planes)


# ---------- CREATE ----------

@bp.get("/new")
def new_route():
    # empty form
    values = {"stops": "0", "status": "active", "codeshare": False}
    return render_template("routes/form.html", route=None, values=values, errors={},
                           airlines=_airlines_for_form(), statuses=STATUSES,
                           stop_choices=STOP_CHOICES, notes_max=NOTES_MAX)


@bp.post("/new")
def create_route():
    values, errors, data = _read_form()
    if not errors:
        try:
            with get_cursor(commit=True) as cur:
                cur.execute(queries.INSERT_ROUTE, data)
                new_id = cur.lastrowid
            flash(f"Route {values['source_iata']} → {values['dest_iata']} was added.", "success")
            return redirect(url_for("routes.detail", route_id=new_id))
        except IntegrityError:
            # a database rule (FK, UNIQUE, CHECK) said no
            errors["dest_iata"] = "The database did not accept this route. Please check the values."

    airline_id = int(values["airline_id"]) if values["airline_id"].isdigit() else None
    return render_template("routes/form.html", route=None, values=values, errors=errors,
                           airlines=_airlines_for_form(airline_id), statuses=STATUSES,
                           stop_choices=STOP_CHOICES, notes_max=NOTES_MAX), 400


# ---------- UPDATE ----------

@bp.get("/<int:route_id>/edit")
def edit_route(route_id):
    route = _find_or_404(route_id)
    # fill the form with the saved values
    values = {
        "source_iata": route["source_iata"] or "",
        "dest_iata": route["dest_iata"] or "",
        "airline_id": str(route["airline_id"] or ""),
        "stops": str(route["stops"]),
        "codeshare": bool(route["codeshare"]),
        "status": route["status"],
        "notes": route["notes"] or "",
    }
    return render_template("routes/form.html", route=route, values=values, errors={},
                           airlines=_airlines_for_form(route["airline_id"]), statuses=STATUSES,
                           stop_choices=STOP_CHOICES, notes_max=NOTES_MAX)


@bp.post("/<int:route_id>/edit")
def update_route(route_id):
    route = _find_or_404(route_id)
    values, errors, data = _read_form(route_id)
    if not errors:
        try:
            with get_cursor(commit=True) as cur:
                cur.execute(queries.UPDATE_ROUTE, data + (route_id,))
            flash("Changes were saved.", "success")
            return redirect(url_for("routes.detail", route_id=route_id))
        except IntegrityError:
            errors["dest_iata"] = "The database did not accept these values. Please check them."

    airline_id = int(values["airline_id"]) if values["airline_id"].isdigit() else route["airline_id"]
    return render_template("routes/form.html", route=route, values=values, errors=errors,
                           airlines=_airlines_for_form(airline_id), statuses=STATUSES,
                           stop_choices=STOP_CHOICES, notes_max=NOTES_MAX), 400


# ---------- DELETE ----------

# Only POST: a normal link cannot delete anything by accident
@bp.post("/<int:route_id>/delete")
def delete_route(route_id):
    with get_cursor(commit=True) as cur:
        cur.execute(queries.DELETE_ROUTE, (route_id,))
        deleted = cur.rowcount
    if deleted:
        flash(f"Route #{route_id} was deleted.", "success")
    else:
        flash(f"Route #{route_id} was not found.", "error")
    return redirect(url_for("routes.list_routes"))



# ---------- EXTRA: statistics and one-stop search ----------

@bp.get("/stats")
def stats():
    # One-stop search form (GET). Both codes are checked before the query.
    source = request.args.get("source", "").strip().upper()
    dest = request.args.get("dest", "").strip().upper()
    searched = bool(source or dest)
    errors = {}
    connections = []
    direct_count = 0

    if searched:
        with get_cursor() as cur:
            for field, code, label in (("source", source, "From"), ("dest", dest, "To")):
                if not IATA_PATTERN.match(code):
                    errors[field] = "Use a 3-letter IATA code (for example ESB)."
                else:
                    cur.execute(queries.GET_AIRPORT_BY_IATA, (code,))
                    if cur.fetchone() is None:
                        errors[field] = f"No airport with the code {code}."
            if not errors and source == dest:
                errors["dest"] = "Arrival must be different from departure."

            if not errors:
                cur.execute(queries.DIRECT_ROUTE_COUNT, (source, dest))
                direct_count = cur.fetchone()["n"]
                cur.execute(queries.ONE_STOP_CONNECTIONS, (source, dest))
                connections = cur.fetchall()

    with get_cursor() as cur:
        cur.execute(queries.BUSIEST_AIRPORTS)
        busiest = cur.fetchall()

    return render_template("routes/stats.html", source=source, dest=dest, searched=searched,
                           errors=errors, connections=connections,
                           direct_count=direct_count, busiest=busiest)