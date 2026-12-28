"""Regression tests for the Home view's circular navigation geometry."""

import math

import pytest

from ui.views.home_view import HomeView


@pytest.mark.parametrize("size", [600, 480, 360])
def test_home_navigation_buttons_are_evenly_spaced_on_a_circle(size: float) -> None:
    button_size = 110
    positions = HomeView._circular_button_positions(size, button_size)
    scale = size / HomeView.DESIGN_SIZE
    center = size / 2
    expected_radius = HomeView.NAVIGATION_RADIUS * scale

    assert len(positions) == 6

    angles = []
    for left, top in positions:
        button_center_x = left + button_size * scale / 2
        button_center_y = top + button_size * scale / 2
        radius = math.hypot(
            button_center_x - center,
            button_center_y - center,
        )
        assert radius == pytest.approx(expected_radius)

        angles.append(
            math.degrees(
                math.atan2(
                    button_center_y - center,
                    button_center_x - center,
                )
            )
        )

    angular_gaps = [
        (next_angle - angle) % 360
        for angle, next_angle in zip(angles, angles[1:] + angles[:1], strict=True)
    ]
    assert angular_gaps == pytest.approx([60] * 6)


@pytest.mark.parametrize("size", [600, 480, 360])
def test_home_navigation_buttons_remain_inside_the_navigation_stack(
    size: float,
) -> None:
    button_size = 110 * size / HomeView.DESIGN_SIZE
    positions = HomeView._circular_button_positions(size, 110)

    for left, top in positions:
        assert left >= 0
        assert top >= 0
        assert left + button_size <= size
        assert top + button_size <= size
