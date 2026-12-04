from collections.abc import Mapping
import logging
from threading import Lock

import structlog

_configured = False
_configuration_lock = Lock()
_HANDLER_MARKER = "_netpulse_json_handler"
_SENSITIVE_FIELD_NAMES = {
    "password",
    "token",
    "api_key",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "hashed_password",
}


def _remove_raw_exception_fields(_logger, _method_name, event_dict):
    event_dict.pop("exc_info", None)
    event_dict.pop("exception", None)
    return event_dict


def _redact_value(value):
    if isinstance(value, Mapping):
        return {
            key: (
                "***"
                if isinstance(key, str)
                and key.casefold() in _SENSITIVE_FIELD_NAMES
                else _redact_value(nested_value)
            )
            for key, nested_value in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact_value(item) for item in value)
    return value


def _redact_sensitive_fields(_logger, _method_name, event_dict):
    for key, value in event_dict.items():
        if isinstance(key, str) and key.casefold() in _SENSITIVE_FIELD_NAMES:
            event_dict[key] = "***"
        else:
            event_dict[key] = _redact_value(value)
    return event_dict


def configure_logging(level: int = logging.INFO) -> None:
    global _configured

    with _configuration_lock:
        if _configured:
            return

        shared_processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
            _remove_raw_exception_fields,
        ]
        structlog.configure(
            processors=[
                *shared_processors,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

        formatter = structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                _remove_raw_exception_fields,
                _redact_sensitive_fields,
                structlog.processors.JSONRenderer(),
            ],
        )
        app_logger = logging.getLogger("app")
        handler = next(
            (
                candidate
                for candidate in app_logger.handlers
                if getattr(candidate, _HANDLER_MARKER, False)
            ),
            None,
        )
        if handler is None:
            handler = logging.StreamHandler()
            setattr(handler, _HANDLER_MARKER, True)
            app_logger.addHandler(handler)
        handler.setFormatter(formatter)
        app_logger.setLevel(level)
        app_logger.propagate = False
        _configured = True
