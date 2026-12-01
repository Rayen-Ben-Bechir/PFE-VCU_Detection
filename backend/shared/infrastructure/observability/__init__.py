"""Observability boundary; structured logging is the next implementation step."""
import logging


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
