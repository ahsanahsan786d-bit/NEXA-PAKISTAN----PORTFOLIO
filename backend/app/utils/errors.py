"""
Centralized error types + Flask error handlers.

Every error response follows the same JSON shape:
    { "error": "<machine readable code>", "message": "<human readable>", "details": {...optional...} }

This makes the frontend's error handling uniform instead of guessing the
shape of each failure.
"""
from flask import jsonify


class ApiError(Exception):
    status_code = 500
    error_code = "internal_error"

    def __init__(self, message, status_code=None, error_code=None, details=None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details

    def to_dict(self):
        payload = {"error": self.error_code, "message": self.message}
        if self.details:
            payload["details"] = self.details
        return payload


class ValidationError(ApiError):
    status_code = 422
    error_code = "validation_error"


class NotFoundError(ApiError):
    status_code = 404
    error_code = "not_found"


class AuthError(ApiError):
    status_code = 401
    error_code = "unauthorized"


class ForbiddenError(ApiError):
    status_code = 403
    error_code = "forbidden"


class ConflictError(ApiError):
    status_code = 409
    error_code = "conflict"


class RateLimitError(ApiError):
    status_code = 429
    error_code = "rate_limited"


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        response = jsonify(err.to_dict())
        response.status_code = err.status_code
        return response

    @app.errorhandler(404)
    def handle_404(err):
        return jsonify({"error": "not_found", "message": "Resource not found."}), 404

    @app.errorhandler(405)
    def handle_405(err):
        return jsonify({"error": "method_not_allowed", "message": "Method not allowed on this endpoint."}), 405

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled exception")
        return jsonify({"error": "internal_error", "message": "Something went wrong on our end."}), 500
