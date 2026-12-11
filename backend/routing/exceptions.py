"""Domain errors and the single JSON error shape used by the API."""
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ServiceError(Exception):
    status_code = 502
    code = "provider_error"

    def __init__(self, message, *, field=None):
        super().__init__(message)
        self.message = message
        self.field = field


class ProviderUnavailable(ServiceError):
    code = "provider_unavailable"


class ProviderRateLimited(ServiceError):
    status_code = 429
    code = "rate_limited"


class ProviderConfigError(ServiceError):
    status_code = 503
    code = "provider_configuration"


class InvalidLocation(ServiceError):
    status_code = 400
    code = "invalid_location"


class NoRouteFound(ServiceError):
    status_code = 422
    code = "no_route"


def _error(code, message, status, fields=None, headers=None):
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    return Response(body, status=status, headers=headers)


def api_exception_handler(exc, context):
    if isinstance(exc, ServiceError):
        fields = {exc.field: [exc.message]} if exc.field else None
        return _error(exc.code, exc.message, exc.status_code, fields)

    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    if response.status_code == 400 and isinstance(data, dict):
        first = next(iter(data.values()), "Invalid request.")
        message = first[0] if isinstance(first, list) else str(first)
        return _error("validation_error", str(message), 400, fields=data)
    message = data.get("detail", "Request failed.") if isinstance(data, dict) else "Request failed."
    code = "throttled" if response.status_code == 429 else "request_error"
    return _error(code, str(message), response.status_code, headers=dict(response.items()))
