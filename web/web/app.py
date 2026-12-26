import os

from flask import Flask, render_template

# Modüller: her ekip üyesi kendi modülünü buraya ekler
from web.airports.views import bp as airports_bp
from web.airlines.views import bp as airlines_bp
from web.routes.views import bp as routes_bp
from web.planes.views import bp as planes_bp  # Cansu Kurtulan
from web.countries.views import bp as countries_bp  # Eren Suslu

app = Flask(__name__)
# Needed for flash messages and sessions (set SECRET_KEY in .env)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-secret")

# Modülleri siteye bağla
app.register_blueprint(airports_bp)  # Airports
app.register_blueprint(airlines_bp)  # Airlines
app.register_blueprint(routes_bp)  # Routes
app.register_blueprint(planes_bp)  # Planes - Cansu Kurtulan
app.register_blueprint(countries_bp)  # Countries - Eren Suslu


@app.route("/")
def index():
    # Ortak ana sayfa
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
