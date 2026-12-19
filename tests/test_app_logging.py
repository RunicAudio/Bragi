# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Test the application's console logging controls."""

import logging

from core.app_logging import configure_logging, set_developer_diagnostics


def test_console_logging_defaults_to_info():
    configure_logging()
    assert logging.getLogger("bragi").level == logging.INFO


def test_developer_diagnostics_enables_debug_output():
    configure_logging()
    set_developer_diagnostics(True)
    assert logging.getLogger("bragi").level == logging.DEBUG
    set_developer_diagnostics(False)
    assert logging.getLogger("bragi").level == logging.INFO
