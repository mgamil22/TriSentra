from flask import Blueprint


blueprint = Blueprint(
    "password_checker",
    __name__,
    url_prefix="/password-checker",
    static_folder="static",
    template_folder="templates",
)


def register(app):
    from . import routes

    app.register_blueprint(routes.blueprint)
