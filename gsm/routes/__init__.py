"""Flask Blueprints for Git Smart Manager."""

from gsm.routes.projects import projects_bp
from gsm.routes.git_ops import git_ops_bp
from gsm.routes.ota import ota_bp
from gsm.routes.settings import settings_bp
from gsm.routes.dialogs import dialogs_bp


def register_blueprints(flask_app) -> None:
    """Register all application Blueprints onto the Flask app."""
    flask_app.register_blueprint(projects_bp)
    flask_app.register_blueprint(git_ops_bp)
    flask_app.register_blueprint(ota_bp)
    flask_app.register_blueprint(settings_bp)
    flask_app.register_blueprint(dialogs_bp)
