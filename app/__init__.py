import os
from datetime import timedelta
from zoneinfo import ZoneInfo

from flask import Flask, redirect, url_for

from . import login_monitor, password_checker
from .awareness_quiz import routes as awareness_quiz_routes


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_URL=os.getenv("DATABASE_URL"),
        SECRET_KEY=os.getenv("SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("TRISENTRA_SECURE_COOKIES", "1") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        MAX_CONTENT_LENGTH=4096,
        DISPLAY_ZONE=os.getenv("TRISENTRA_TIME_ZONE", "Africa/Cairo"),
    )
    if config:
        app.config.update(config)
    if not app.config["DATABASE_URL"] or len(app.config["SECRET_KEY"] or "") < 32:
        raise RuntimeError("Set DATABASE_URL and a SECRET_KEY of at least 32 characters.")
    zone = ZoneInfo(app.config["DISPLAY_ZONE"])
    app.jinja_env.filters["display_time"] = lambda value: value.astimezone(zone).strftime(
        "%d %b %Y, %H:%M"
    )

    login_monitor.register(app)
    password_checker.register(app)
    app.register_blueprint(awareness_quiz_routes.blueprint)

    @app.context_processor
    def navigation():
        return dict(current_endpoints=app.view_functions)

    @app.get("/")
    def index():
        return redirect(url_for("login_monitor.dashboard"))

    @app.after_request
    def security_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        return response

    return app
