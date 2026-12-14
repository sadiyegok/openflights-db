from flask import Flask, render_template

# Modüller: her ekip üyesi kendi modülünü buraya ekler
from web.airports.routes import bp as airports_bp

app = Flask(__name__)

# Modülleri siteye bağla
app.register_blueprint(airports_bp)  # Airports


@app.route("/")
def index():
    # Ortak ana sayfa
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
