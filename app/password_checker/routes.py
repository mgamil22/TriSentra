from flask import render_template

from . import blueprint


@blueprint.get("/")
def index():
    return render_template("password_checker/index.html")
