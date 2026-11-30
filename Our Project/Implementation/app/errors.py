"""Errors raised by the business logic layer and turned into HTTP responses by the API layer."""


class ServiceError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFound(ServiceError):
    status_code = 404


class Conflict(ServiceError):
    """A business rule would be broken, e.g. a duplicate enrollment or overlapping booking."""

    status_code = 409


class Forbidden(ServiceError):
    status_code = 403


class Unauthorized(ServiceError):
    status_code = 401
