"""Flask web server for the Attendance Margin Calculator application."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from calculator import (
    DEFAULT_TARGET,
    MAX_CLASSES,
    calculate_margin,
    calculate_summary,
    get_sample_subjects,
    validate_attendance_payload,
)


def _load_dotenv_file(env_path: Path) -> None:
    """Minimal .env loader that populates unset environment variables."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_file(Path(__file__).resolve().parent / ".env")


def _get_default_target() -> float:
    raw = os.getenv("DEFAULT_TARGET_PERCENT", str(DEFAULT_TARGET))
    try:
        val = float(raw)
        return val if 1 <= val <= 100 else DEFAULT_TARGET
    except ValueError:
        return DEFAULT_TARGET


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-local-change-me")
    app.config["JSON_SORT_KEYS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024  # 128 KB safety limit

    @app.after_request
    def _security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            default_target=_get_default_target(),
            max_classes=MAX_CLASSES,
        )

    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "app": "Attendance Margin Calculator",
                "default_target": _get_default_target(),
            }
        )

    @app.get("/api/presets")
    def presets():
        return jsonify({"subjects": get_sample_subjects()})

    @app.post("/api/calculate")
    def calculate():
        payload = request.get_json(silent=True)
        if payload is None:
            return (
                jsonify(
                    {
                        "error": "Invalid JSON request body.",
                        "field_errors": {"form": "Request body must be valid JSON."},
                    }
                ),
                400,
            )
        parsed, errors = validate_attendance_payload(payload)
        if errors or parsed is None:
            return (
                jsonify(
                    {
                        "error": "Please fix the highlighted fields and try again.",
                        "field_errors": errors,
                    }
                ),
                400,
            )
        result = calculate_margin(parsed.attended, parsed.total, parsed.target, parsed.subject)
        return jsonify(result)

    @app.post("/api/summary")
    def summary():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return (
                jsonify(
                    {
                        "error": "Invalid JSON request body.",
                        "field_errors": {"form": "Request body must be valid JSON."},
                    }
                ),
                400,
            )
        result, errors = calculate_summary(payload.get("subjects"))
        if errors or result is None:
            return (
                jsonify(
                    {
                        "error": "Unable to calculate semester summary.",
                        "field_errors": errors,
                    }
                ),
                400,
            )
        return jsonify(result)

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        return (
            render_template(
                "index.html",
                default_target=_get_default_target(),
                max_classes=MAX_CLASSES,
            ),
            404,
        )

    @app.errorhandler(413)
    def too_large(_err):
        return jsonify({"error": "Request payload is too large."}), 413

    @app.errorhandler(500)
    def server_error(_err):
        return jsonify({"error": "An unexpected server error occurred. Please try again."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").strip().lower() in {"1", "true", "yes"}
    app.run(host=host, port=port, debug=debug)
