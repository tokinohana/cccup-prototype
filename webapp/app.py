import os
from flask import Flask, redirect, flash, url_for, request, session
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect, CSRFError
from datetime import datetime
from dotenv import load_dotenv

# blueprints
from webapp.main import main_bp
from webapp.registration import registration_bp
from webapp.admin import admin_bp
from webapp.matches import matches_bp
from webapp.masbot import masbot_bp
from webapp.api import api_bp
from webapp.config import config
from webapp.db import db

from werkzeug.exceptions import RequestEntityTooLarge

load_dotenv()

migrate = Migrate()
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object("webapp.config.Config")

    # ---- FIX for Heroku Postgres ----
    DATABASE_URL = os.getenv("DATABASE_URL")
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL not set")

    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

    app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    app.config["SESSION_COOKIE_NAME"] = "session"

    if "DYNO" in os.environ:
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "connect_args": {"sslmode": "require"}
        }

    app.config["WTF_CSRF_TIME_LIMIT"] = 3600
    app.config["PERMANENT_SESSION_LIFETIME"] = 3600

    from webapp.main import models as main_models
    from webapp.registration import models as registration_models
    from webapp.admin import models as admin_models
    from webapp.matches import models as matches_models


    # --- Init extensions ---
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # --- Register blueprints ---
    app.register_blueprint(main_bp, url_prefix="/")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(registration_bp, url_prefix="/daftar")
    app.register_blueprint(matches_bp, url_prefix="/matches")
    app.register_blueprint(masbot_bp, url_prefix="/masbot")
    app.register_blueprint(api_bp, url_prefix="/api")

    if app.config["ENV"] == "development":
        app.static_folder = "static"
        app.add_url_rule(
            "/static/uploads/<filename>",
            endpoint="uploads",
            view_func=app.send_static_file,
        )

    # --- Jinja filters ---
    def todatetime(value, fmt="%Y-%m-%dT%H:%M:%S.%f"):
        return datetime.strptime(value, fmt)

    app.jinja_env.filters["todatetime"] = todatetime

    # --- Error handler ---
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        flash("Sesi Anda telah berakhir. Silakan login ulang.", "warning")

        user_type = session.get("user_type")
        next_url = request.url

        if user_type == "admin":
            return redirect(url_for("admin_bp.login", next=next_url))
        else:
            return redirect(url_for("registration_bp.login", next=next_url))
    
    @app.errorhandler(RequestEntityTooLarge)
    def file_too_large(e):
        flash("Ukuran file terlalu besar. Maksimal 10MB.", "error")
        return redirect(url_for("registration_bp.dashboard"))

    @app.errorhandler(404)
    def page_not_found(e):
        flash("Halaman tidak ditemukan.", "error")
        return redirect(url_for("main_bp.home"))

    @app.errorhandler(500)
    def internal_server_error(e):
        flash("Terjadi kesalahan server. Jika koneksi Anda lambat: ganti jaringan dan coba unggah lagi.", "error")
        return redirect(url_for("main_bp.home"))

    return app
