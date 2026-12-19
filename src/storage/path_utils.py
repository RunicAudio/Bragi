# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""
src/storage/path_utils.py
=========================
Platform-agnostic sandboxed directory management for user storage.
"""

from pathlib import Path
import sys


def get_app_data_dir(app_name: str = "Bragi") -> Path:
    """
    Returns a platform-agnostic, sandboxed directory path for user application data[cite: 51].
    - Windows: %APPDATA%/Bragi[cite: 51]
    - macOS: ~/Library/Application Support/Bragi[cite: 51]
    - Linux / Unix: ~/.config/Bragi[cite: 51]
    """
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
    """Returns the path to the SQLite analytics database[cite: 51]."""
    return get_app_data_dir() / db_name


def get_user_instruments_path(filename: str = "custom_instruments.json") -> Path:
    """Returns the path to custom instrument profiles storage[cite: 51]."""
    return get_app_data_dir() / filename


def get_settings_path(filename: str = "settings.json") -> Path:
    """Returns the path to application configuration settings[cite: 51]."""
    return get_app_data_dir() / filename
