from flask import Blueprint


blueprint = Blueprint(
    "awareness_quiz",
    __name__,
    url_prefix="/awareness-quiz",
    template_folder="templates",
)
