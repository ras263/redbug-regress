"""Приложение регресс-тестирования REST API users.bugred.ru."""

from .client import BASE_URL, ApiResponse, Client, NetworkError
from .methods import METHODS, MagicSearchMethod, StubMethod, StubResult, get_method, get_methods

__all__ = [
    "BASE_URL",
    "ApiResponse",
    "Client",
    "NetworkError",
    "METHODS",
    "MagicSearchMethod",
    "StubMethod",
    "StubResult",
    "get_method",
    "get_methods",
]
