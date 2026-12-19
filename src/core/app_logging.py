# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Configure concise application logging and optional developer diagnostics."""

import logging
import sys


_APP_LOGGER_NAME = "bragi"
_LOG_FORMAT = "[%(levelname)s] %(message)s"


def configure_logging(developer_diagnostics: bool = False) -> None:
    """Set up one console handler for Bragi's application logs."""
    app_logger = logging.getLogger(_APP_LOGGER_NAME)

    if not app_logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        app_logger.addHandler(handler)

    app_logger.propagate = False
    app_logger.setLevel(logging.DEBUG if developer_diagnostics else logging.INFO)


def set_developer_diagnostics(enabled: bool) -> None:
    """Show detailed diagnostic messages only when explicitly enabled."""
    app_logger = logging.getLogger(_APP_LOGGER_NAME)
    app_logger.setLevel(logging.DEBUG if enabled else logging.INFO)
    app_logger.info(
        "Developer diagnostics %s.",
        "enabled" if enabled else "disabled",
    )
