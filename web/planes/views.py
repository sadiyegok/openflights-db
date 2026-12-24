# Author: Cansu Kurtulan
# Aircraft management: list, search, create, update, delete and statistics.

import math
import mysql.connector

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for
)

from web.db import get_cursor
from web.planes import queries
from web.planes.validation import parse_filters, validate_plane


bp = Blueprint(
    "planes",
    __name__,
    url_prefix="/planes",
    template_folder="templates"
)

PER_PAGE = 25


def _filter_params(filters):
    return (
        filters["name"], filters["name"],
        filters["manufacturer"], filters["manufacturer"],
        filters["iata_code"], filters["iata_code"],
        filters["icao_code"], filters["icao_code"]
    )


def _find_or_404(plane_id):
    with get_cursor() as cur:
        cur.execute(queries.GET_PLANE, (plane_id,))
        plane = cur.fetchone()

    if plane is None:
        abort(404)

    return plane


def _plane_values(data):
    return (
        data["name"],
        data["manufacturer"],
        data["iata_code"],
        data["icao_code"]
    )


# READ and SEARCH
@bp.get("/")
def list_planes():
    filters = parse_filters(request.args)

    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    params = _filter_params(filters)

    with get_cursor() as cur:
        cur.execute(queries.COUNT_PLANES, params)
        total = cur.fetchone()["total"]

        total_pages = max(1, math.ceil(total / PER_PAGE))
        page = min(page, total_pages)

        offset = (page - 1) * PER_PAGE

        cur.execute(
            queries.LIST_PLANES,
            params + (PER_PAGE, offset)
        )

        planes = cur.fetchall()

        cur.execute(queries.LIST_MANUFACTURERS)
        manufacturers = [
            row["manufacturer"] for row in cur.fetchall()
        ]

    return render_template(
        "planes/list.html",
        planes=planes,
        manufacturers=manufacturers,
        filters=filters,
        total=total,
        page=page,
        total_pages=total_pages
    )


# Aircraft details
@bp.get("/<int:plane_id>")
def detail(plane_id):
    plane = _find_or_404(plane_id)

    return render_template(
        "planes/detail.html",
        plane=plane
    )


# CREATE form
@bp.get("/new")
def new_plane():
    return render_template(
        "planes/form.html",
        plane=None,
        form={},
        errors={}
    )


# CREATE operation
@bp.post("/new")
def create_plane():
    data, errors = validate_plane(request.form)

    if errors:
        return render_template(
            "planes/form.html",
            plane=None,
            form=request.form,
            errors=errors
        ), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.INSERT_PLANE,
                _plane_values(data)
            )

            plane_id = cur.lastrowid

    except mysql.connector.Error:
        return render_template(
            "planes/form.html",
            plane=None,
            form=request.form,
            errors={"_form": "Could not create aircraft."}
        ), 400

    flash("Aircraft added successfully.", "success")

    return redirect(
        url_for("planes.detail", plane_id=plane_id)
    )


# UPDATE form
@bp.get("/<int:plane_id>/edit")
def edit_plane(plane_id):
    plane = _find_or_404(plane_id)

    return render_template(
        "planes/form.html",
        plane=plane,
        form=plane,
        errors={}
    )


# UPDATE operation
@bp.post("/<int:plane_id>/edit")
def update_plane(plane_id):
    plane = _find_or_404(plane_id)

    data, errors = validate_plane(request.form)

    if errors:
        return render_template(
            "planes/form.html",
            plane=plane,
            form=request.form,
            errors=errors
        ), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.UPDATE_PLANE,
                _plane_values(data) + (plane_id,)
            )

    except mysql.connector.Error:
        return render_template(
            "planes/form.html",
            plane=plane,
            form=request.form,
            errors={"_form": "Could not update aircraft."}
        ), 400

    flash("Aircraft updated successfully.", "success")

    return redirect(
        url_for("planes.detail", plane_id=plane_id)
    )


# DELETE operation
@bp.post("/<int:plane_id>/delete")
def delete_plane(plane_id):
    _find_or_404(plane_id)

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.DELETE_PLANE,
                (plane_id,)
            )

    except mysql.connector.Error:
        flash("Could not delete aircraft.", "error")

        return redirect(
            url_for("planes.detail", plane_id=plane_id)
        )

    flash("Aircraft deleted successfully.", "success")

    return redirect(url_for("planes.list_planes"))


# STATISTICS
@bp.get("/stats")
def stats():
    top_routes = []
    route_stats_available = False

    with get_cursor() as cur:
        cur.execute(queries.STATS_SUMMARY)
        summary = cur.fetchone()

        cur.execute(
            queries.STATS_BY_MANUFACTURER,
            (1,)
        )

        by_manufacturer = cur.fetchall()

        try:
            cur.execute(
                queries.STATS_TOP_ROUTES,
                (15,)
            )

            top_routes = cur.fetchall()
            route_stats_available = True

        except mysql.connector.Error:
            pass

    return render_template(
        "planes/stats.html",
        summary=summary,
        by_manufacturer=by_manufacturer,
        top_routes=top_routes,
        route_stats_available=route_stats_available
    )
