from flask import Flask, jsonify, request
from backend.airlines_repo import (
    create_airline,
    delete_airline,
    list_airlines,
    search_airlines,
    update_airline,
)

# Planes API - Cansu Kurtulan
from web.planes.api import api_bp as planes_api_bp

app = Flask(__name__)
app.register_blueprint(planes_api_bp)


@app.get("/api/airlines")
def api_list_airlines():
    limit = int(request.args.get("limit", 50))
    offset = int(request.args.get("offset", 0))
    return jsonify(list_airlines(limit=limit, offset=offset))


@app.get("/api/airlines/search")
def api_search_airlines():
    rows = search_airlines(
        name=request.args.get("name") or None,
        country=request.args.get("country") or None,
        iata=request.args.get("iata") or None,
        icao=request.args.get("icao") or None,
        active=request.args.get("active") or None,
    )
    return jsonify(rows)


@app.post("/api/airlines")
def api_create_airline():
    data = request.get_json(force=True)
    create_airline(
        airline_id=data["airline_id"],
        name=data["name"],
        alias=data.get("alias"),
        iata=data.get("iata"),
        icao=data.get("icao"),
        callsign=data.get("callsign"),
        country=data.get("country"),
        active=data.get("active", "Y"),
    )
    return jsonify({"status": "created"}), 201


@app.put("/api/airlines/<int:airline_id>")
def api_update_airline(airline_id):
    data = request.get_json(force=True)
    update_airline(
        airline_id=airline_id,
        name=data["name"],
        alias=data.get("alias"),
        iata=data.get("iata"),
        icao=data.get("icao"),
        callsign=data.get("callsign"),
        country=data.get("country"),
        active=data.get("active", "Y"),
    )
    return jsonify({"status": "updated"})


@app.delete("/api/airlines/<int:airline_id>")
def api_delete_airline(airline_id):
    delete_airline(airline_id)
    return jsonify({"status": "deleted"})


if __name__ == "__main__":
    app.run(debug=True)
