# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Shared viewport-constrained layout helpers for modal content."""

import flet as ft


def scrollable_modal_content(
    controls: list[ft.Control],
    *,
    width: int,
    height: int,
    padding: int | ft.Padding = 12,
    spacing: int = 10,
) -> ft.Container:
    """Build modal content that shrinks to dialog constraints and scrolls."""
    return ft.Container(
        content=ft.Column(
            controls=controls,
            tight=True,
            spacing=spacing,
            scroll=ft.ScrollMode.AUTO,
        ),
        width=width,
        height=height,
        max_width=width,
        max_height=height,
        padding=padding,
    )
