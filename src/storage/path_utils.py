# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Build the folders Bragi uses to store settings and progress."""

import sys
from pathlib import Path


def get_app_data_dir(app_name: str = "Bragi") -> Path:
    """Create and return Bragi's user data folder for the current operating system."""
    home = Path.home()

    if sys.platform == "win32":
        base_dir = home / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base_dir = home / "Library" / "Application Support"
    else:
        base_dir = home / ".config"

    app_dir = base_dir / app_name
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir


def get_db_path(db_name: str = "bragi_progress.db") -> Path:
    """Return the path where Bragi stores practice progress in SQLite."""
    return get_app_data_dir() / db_name


def get_user_instruments_path(filename: str = "custom_instruments.json") -> Path:
    """Return the path where Bragi stores custom instrument profiles."""
    return get_app_data_dir() / filename


def get_settings_path(filename: str = "settings.json") -> Path:
    """Return the path where Bragi stores application settings."""
    return get_app_data_dir() / filename
