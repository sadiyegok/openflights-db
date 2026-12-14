from flask import Blueprint, abort, render_template

bp = Blueprint("airports", __name__, url_prefix="/airports", template_folder="templates")

# Görünüm için örnek veri (sonra veritabanından gelecek)
SAMPLE_AIRPORTS = [
    dict(airport_id=1, name="Goroka Airport", city="Goroka", country_name="Papua New Guinea",
         iata_code="GKA", icao_code="AYGA", latitude=-6.081690, longitude=145.391998,
         altitude_ft=5282, timezone=10, dst="U", tz_timezone="Pacific/Port_Moresby",
         airport_type="airport", data_source="OurAirports"),
    dict(airport_id=1701, name="Atatürk International Airport", city="Istanbul", country_name="Turkey",
         iata_code="ISL", icao_code="LTBA", latitude=40.976898, longitude=28.814600,
         altitude_ft=163, timezone=3, dst="E", tz_timezone="Europe/Istanbul",
         airport_type="airport", data_source="OurAirports"),
    dict(airport_id=3830, name="Chicago O'Hare International Airport", city="Chicago",
         country_name="United States", iata_code="ORD", icao_code="KORD",
         latitude=41.978600, longitude=-87.904800, altitude_ft=672, timezone=-6, dst="A",
         tz_timezone="America/Chicago", airport_type="airport", data_source="OurAirports"),
    dict(airport_id=5743, name="Kili Airport", city="Kili Island", country_name="Marshall Islands",
         iata_code="KIO", icao_code="Q51", latitude=5.644515, longitude=169.119507,
         altitude_ft=5, timezone=12, dst="U", tz_timezone="Pacific/Majuro",
         airport_type="airport", data_source="OurAirports"),
]


def _find_or_404(airport_id):
    # Örnek veriden havalimanını bulur, yoksa 404
    for airport in SAMPLE_AIRPORTS:
        if airport["airport_id"] == airport_id:
            return airport
    abort(404)


@bp.get("/")
def list_airports():
    # Havalimanı listesi
    return render_template("airports/list.html", airports=SAMPLE_AIRPORTS)


@bp.get("/<int:airport_id>")
def detail(airport_id):
    # Havalimanı detay sayfası
    return render_template("airports/detail.html", airport=_find_or_404(airport_id))


@bp.get("/new")
def new_airport():
    # Boş ekleme formu
    return render_template("airports/form.html", airport=None)


@bp.get("/<int:airport_id>/edit")
def edit_airport(airport_id):
    # Dolu düzenleme formu
    return render_template("airports/form.html", airport=_find_or_404(airport_id))
