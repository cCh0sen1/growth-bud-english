import os

from flask import Flask, render_template, session

from config import Config
from database.db import close_db, init_db
from database.seed import seed_questions
from routes.admin import admin_bp
from routes.learning import learning_bp
from routes.main import main_bp
from routes.records import records_bp
from routes.statistics import statistics_bp


def create_app(config_object=Config, *, database_path=None):
    app = Flask(__name__)
    app.config.from_object(config_object)
    if database_path is not None:
        app.config["DATABASE"] = database_path

    app.teardown_appcontext(close_db)
    app.register_blueprint(main_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(records_bp)
    app.register_blueprint(statistics_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        return {"active_user_id": session.get("user_id")}

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    with app.app_context():
        init_db()
        seed_questions()
    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("EARLY_EDU_PORT", "5055"))
    app.run(host="127.0.0.1", port=port, debug=False)

