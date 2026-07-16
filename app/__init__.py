"""Smart Doctor AI - Offline Bangla Health Assistant."""
import os

from flask import Flask

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
ML_DIR = os.path.join(BASE_DIR, "ml")
DB_PATH = os.path.join(BASE_DIR, "smartdoctor.db")


def create_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    app.config["JSON_AS_ASCII"] = False
    app.json.ensure_ascii = False  # Bangla text must survive JSON responses

    from . import database
    database.init_db()

    from .routes import bp
    app.register_blueprint(bp)

    return app
