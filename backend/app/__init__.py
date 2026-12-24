import os
from dotenv import load_dotenv
from flask import Flask
from app.config import Config
from app.extensions import cors, db, jwt, sock
from app.utils.responses import error_response


def create_app(config_class=Config):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    jwt.init_app(app)
    sock.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    @jwt.unauthorized_loader
    def _missing_token(reason):
        return error_response("Authentication required.", 401)

    @jwt.invalid_token_loader
    def _invalid_token(reason):
        return error_response("Invalid authentication token.", 401)

    @jwt.expired_token_loader
    def _expired_token(jwt_header, jwt_payload):
        return error_response("Authentication token has expired.", 401)

    # Register blueprints
    from app.routes.health import health_bp
    from app.routes.auth import auth_bp
    from app.routes.matches import matches_bp
    from app.routes.predictions import predictions_bp
    from app.routes.leaderboard import leaderboard_bp
    from app.routes.chat import chat_bp
    from app.routes.ask import ask_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(matches_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(ask_bp)
    app.register_blueprint(admin_bp)

    # Register WebSocket route
    from app.websocket.handlers import register_websocket_handlers
    register_websocket_handlers()

    with app.app_context():
        db.create_all()
        from app.services.match_service import ensure_community_room, ensure_demo_match
        from app.services.auth_service import bootstrap_admin

        ensure_community_room()
        ensure_demo_match()
        bootstrap_admin(
            app.config.get("ADMIN_NAME", "Admin"),
            app.config.get("ADMIN_EMAIL", ""),
            app.config.get("ADMIN_PASSWORD", ""),
        )

    # Start demo simulator once (avoid duplicate worker under Flask reloader)
    if app.config.get("SIMULATOR_ENABLED") and not app.config.get("TESTING"):
        if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
            from app.services.simulator_service import start_simulator
            start_simulator(app)

    @app.teardown_appcontext
    def _shutdown_session(exception=None):
        db.session.remove()

    @app.errorhandler(404)
    def _not_found(err):
        return error_response("Resource not found.", 404)

    @app.errorhandler(500)
    def _server_error(err):
        return error_response("Internal server error.", 500)

    return app
