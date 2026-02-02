"""
SafeRide V2 Logging

Structured logging configuration using loguru.
"""

import sys
from pathlib import Path
from typing import Optional

from loguru import logger


def setup_logging(
    level: str = "INFO",
    log_format: str = "json",
    log_file: Optional[Path] = None,
    rotation: str = "100 MB",
    retention: str = "7 days",
) -> None:
    """
    Configure application logging.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Output format ('json' or 'text')
        log_file: Optional file path for logging
        rotation: Log file rotation size
        retention: Log file retention period
    """
    # Remove default handler
    logger.remove()

    # Define formats
    if log_format == "json":
        fmt = (
            '{{"timestamp":"{time:YYYY-MM-DD HH:mm:ss.SSS}", '
            '"level":"{level}", '
            '"module":"{module}", '
            '"function":"{function}", '
            '"line":{line}, '
            '"message":"{message}"}}'
        )
    else:
        fmt = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )

    # Add stdout handler
    logger.add(
        sys.stdout,
        format=fmt,
        level=level,
        colorize=log_format != "json",
        backtrace=True,
        diagnose=True,
    )

    # Add file handler if specified
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            str(log_file),
            format=fmt,
            level=level,
            rotation=rotation,
            retention=retention,
            compression="gz",
            backtrace=True,
            diagnose=True,
        )

    logger.info(f"Logging configured: level={level}, format={log_format}")


def get_logger(name: str = __name__):
    """
    Get a logger instance with context binding.

    Args:
        name: Logger name (typically module name)

    Returns:
        Logger instance bound with the given name
    """
    return logger.bind(logger_name=name)


class LogContext:
    """Context manager for adding contextual information to logs."""

    def __init__(self, **kwargs):
        """
        Initialize log context.

        Args:
            **kwargs: Key-value pairs to add to log context
        """
        self.context = kwargs
        self._token = None

    def __enter__(self):
        """Enter the context and bind values."""
        self._token = logger.configure(extra=self.context)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context."""
        pass


def log_performance(func):
    """
    Decorator to log function execution time.

    Usage:
        @log_performance
        async def my_function():
            ...
    """
    import asyncio
    import time
    from functools import wraps

    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            result = await func(*args, **kwargs)
            elapsed = (time.perf_counter() - start) * 1000
            logger.debug(
                f"{func.__name__} completed",
                extra={"duration_ms": elapsed, "function": func.__name__},
            )
            return result
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error(
                f"{func.__name__} failed: {e}",
                extra={"duration_ms": elapsed, "function": func.__name__, "error": str(e)},
            )
            raise

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            elapsed = (time.perf_counter() - start) * 1000
            logger.debug(
                f"{func.__name__} completed",
                extra={"duration_ms": elapsed, "function": func.__name__},
            )
            return result
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            logger.error(
                f"{func.__name__} failed: {e}",
                extra={"duration_ms": elapsed, "function": func.__name__, "error": str(e)},
            )
            raise

    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper
