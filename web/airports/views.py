from flask import Blueprint, abort, render_template

from web.airports import queries
from web.db import get_cursor

bp = Blueprint("airports", __name__, url_prefix="/airports", template_folder="templates")

# Listede gösterilecek satır sayısı
PER_PAGE = 50


def _find_or_404(airport_id):
    # Havalimanını veritabanından getirir, yoksa 404
    with get_cursor() as cur:
        cur.execute(queries.GET_AIRPORT, (airport_id,))
        airport = cur.fetchone()
    if airport is None:
        abort(404)
    return airport


@bp.get("/")
def list_airports():
    # Havalimanı listesi (ilk sayfa)
    with get_cursor() as cur:
        cur.execute(queries.LIST_AIRPORTS, (PER_PAGE, 0))
        airports = cur.fetchall()
        cur.execute(queries.COUNT_ALL_AIRPORTS)
        total = cur.fetchone()["total_airports"]
    return render_template("airports/list.html", airports=airports, total=total)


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
