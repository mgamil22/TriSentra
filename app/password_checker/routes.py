from flask import render_template, session

from ..login_monitor.routes import csrf_token
from . import blueprint


@blueprint.get("/")
def index():
    csrf = csrf_token() if session.get("demo_account") else None
    return render_template("password_checker/index.html", csrf=csrf)
