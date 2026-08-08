import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify, request, send_from_directory

from .config import Config
from .db import init_db, register_teardown
from .utils.errors import register_error_handlers


def _configure_logging(app):
    os.makedirs(app.config["LOG_DIR"], exist_ok=True)
    log_path = os.path.join(app.config["LOG_DIR"], "app.log")
    handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    ))
    level = getattr(logging, app.config.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
    handler.setLevel(level)

    app.logger.addHandler(handler)
    app.logger.setLevel(level)
    logging.getLogger("portfolio.mailer").addHandler(handler)
    logging.getLogger("portfolio.mailer").setLevel(level)

    # Also log every request at INFO for a basic access log / audit trail.
    @app.after_request
    def log_request(response):
        app.logger.info(
            "%s %s -> %s (%s)",
            request.method, request.path, response.status_code,
            request.headers.get("X-Forwarded-For", request.remote_addr),
        )
        return response


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["MAX_CONTENT_LENGTH"] = app.config["MAX_CONTENT_LENGTH"]  # enforced by Flask/Werkzeug

    _configure_logging(app)
    init_db(app)
    register_teardown(app)
    register_error_handlers(app)

    # ---- CORS (hand-rolled: no external dependency required) ----
    @app.after_request
    def apply_cors_and_security_headers(response):
        origin = request.headers.get("Origin")
        allowed = app.config["CORS_ORIGINS"]
        if allowed == ["*"]:
            response.headers["Access-Control-Allow-Origin"] = "*"
        elif origin and origin in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Max-Age"] = "86400"

        # Baseline secure headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.route("/api/<path:_any>", methods=["OPTIONS"])
    def cors_preflight(_any):
        return "", 204

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "portfolio-api"})

    # Serves uploaded files in local/dev. In production, point Nginx (or your
    # static host) directly at UPLOAD_DIR instead of routing this through Flask.
    @app.get("/assets/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_DIR"], filename)

    # ---- Blueprints ----
    from .routes import auth, profile, projects, skills, experience, certificates, contact, uploads
    app.register_blueprint(auth.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(projects.bp)
    app.register_blueprint(skills.bp)
    app.register_blueprint(experience.bp)
    app.register_blueprint(certificates.bp)
    app.register_blueprint(contact.bp)
    app.register_blueprint(uploads.bp)

    @app.errorhandler(413)
    def too_large(e):
        return jsonify({"error": "payload_too_large", "message": "File exceeds the maximum allowed size."}), 413

    return app
