"""Errors that application services can raise without knowing HTTP."""


class DomainError(Exception):
    """Base error for expected business-rule failures."""


class NotFoundError(DomainError):
    """Requested domain resource does not exist."""


class AccessDeniedError(DomainError):
    """Caller is not allowed to access the resource."""


class ValidationError(DomainError):
    """A business input is invalid."""


class ExternalServiceUnavailableError(DomainError):
    """A required external provider is temporarily unavailable."""
