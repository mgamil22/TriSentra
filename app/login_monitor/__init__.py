from flask import Blueprint

blueprint = Blueprint(
    "login_monitor",
    __name__,
    url_prefix="/login-monitor",
    static_folder="static",
    template_folder="templates",
)


def register(app):
    from . import commands, routes

    app.register_blueprint(routes.blueprint)
    commands.register_commands(app)
