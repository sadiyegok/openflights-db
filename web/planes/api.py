# Author: Cansu Kurtulan
# REST API for aircraft management.

import mysql.connector

from flask import Blueprint, jsonify, request
from web.db import get_cursor
from web.planes import queries
from web.planes.validation import parse_filters, validate_plane


api_bp = Blueprint(
    "planes_api",
    __name__,
    url_prefix="/api/planes"
)


def get_values(data):
    return (
        data["name"],
        data["manufacturer"],
        data["iata_code"],
        data["icao_code"]
    )


def validate_json():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return None, {"body": "A JSON object is required."}

    for field in ("name", "manufacturer", "iata_code", "icao_code"):
        value = data.get(field)

        if value is not None and not isinstance(value, str):
            return None, {field: "Value must be a string."}

    return validate_plane(data)


# READ and SEARCH
@api_bp.get("")
@api_bp.get("/search")
def api_list_planes():
    filters = parse_filters(request.args)

    try:
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))

        if not 1 <= limit <= 500 or offset < 0:
            raise ValueError

    except ValueError:
        return jsonify({
            "error": "Invalid limit or offset."
        }), 400

    params = (
        filters["name"], filters["name"],
        filters["manufacturer"], filters["manufacturer"],
        filters["iata_code"], filters["iata_code"],
        filters["icao_code"], filters["icao_code"],
        limit, offset
    )

    with get_cursor() as cur:
        cur.execute(queries.LIST_PLANES, params)
        rows = cur.fetchall()

    return jsonify(rows)


# READ one aircraft
@api_bp.get("/<int:plane_id>")
def api_get_plane(plane_id):

    with get_cursor() as cur:
        cur.execute(queries.GET_PLANE, (plane_id,))
        plane = cur.fetchone()

    if plane is None:
        return jsonify({
            "error": "Aircraft not found."
        }), 404

    return jsonify(plane)


# CREATE
@api_bp.post("")
def api_create_plane():
    data, errors = validate_json()

    if errors:
        return jsonify({"errors": errors}), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.INSERT_PLANE,
                get_values(data)
            )

            plane_id = cur.lastrowid

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "Database constraint violation."
        }), 409

    return jsonify({
        "status": "created",
        "plane_id": plane_id
    }), 201


# UPDATE
@api_bp.put("/<int:plane_id>")
def api_update_plane(plane_id):
    data, errors = validate_json()

    if errors:
        return jsonify({"errors": errors}), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.GET_PLANE,
                (plane_id,)
            )

            if cur.fetchone() is None:
                return jsonify({
                    "error": "Aircraft not found."
                }), 404

            cur.execute(
                queries.UPDATE_PLANE,
                get_values(data) + (plane_id,)
            )

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "Database constraint violation."
        }), 409

    return jsonify({
        "status": "updated",
        "plane_id": plane_id
    })


# DELETE
@api_bp.delete("/<int:plane_id>")
def api_delete_plane(plane_id):

    try:
        with get_cursor(commit=True) as cur:
            cur.execute(
                queries.DELETE_PLANE,
                (plane_id,)
            )

            if cur.rowcount == 0:
                return jsonify({
                    "error": "Aircraft not found."
                }), 404

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "Aircraft could not be deleted."
        }), 409

    return jsonify({
        "status": "deleted",
        "plane_id": plane_id
    })
