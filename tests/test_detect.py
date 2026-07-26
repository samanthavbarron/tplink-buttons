"""Unit tests for press detection, calibrated against real TS25 behavior.

Physical presses snap brightness to a 7-level grid (~1/18/34/51/67/84/100),
so a single press moves 16-17%, two presses 32-33, and so on.
"""

from __future__ import annotations

from custom_components.tplink_buttons.coordinator import (
    SwitchSample,
    detect_presses,
)

ANCHOR = SwitchSample(True, 51)
STEP = 16


def test_no_change() -> None:
    assert detect_presses(ANCHOR, SwitchSample(True, 51), STEP) == []


def test_single_up() -> None:
    events = detect_presses(ANCHOR, SwitchSample(True, 67), STEP)
    assert events == [{"button": "brightness_up", "count": 1, "delta": 16}]


def test_single_down() -> None:
    events = detect_presses(ANCHOR, SwitchSample(True, 34), STEP)
    assert events == [{"button": "brightness_down", "count": 1, "delta": -17}]


def test_double_up_in_one_window() -> None:
    events = detect_presses(ANCHOR, SwitchSample(True, 84), STEP)
    assert events == [{"button": "brightness_up", "count": 2, "delta": 33}]


def test_triple_down_in_one_window() -> None:
    events = detect_presses(ANCHOR, SwitchSample(True, 1), STEP)
    assert events == [{"button": "brightness_down", "count": 3, "delta": -50}]


def test_tiny_delta_still_counts_as_one_press() -> None:
    # An off-grid anchor (e.g. legacy 50) yields a +1 delta for one press.
    events = detect_presses(SwitchSample(True, 50), SwitchSample(True, 51), STEP)
    assert events == [{"button": "brightness_up", "count": 1, "delta": 1}]


def test_toggle_off() -> None:
    events = detect_presses(ANCHOR, SwitchSample(False, 51), STEP)
    assert events == [{"button": "toggle", "count": 1, "to_state": "off"}]


def test_toggle_on() -> None:
    events = detect_presses(
        SwitchSample(False, 51), SwitchSample(True, 51), STEP
    )
    assert events == [{"button": "toggle", "count": 1, "to_state": "on"}]


def test_brightness_and_toggle_together() -> None:
    events = detect_presses(ANCHOR, SwitchSample(False, 34), STEP)
    assert {e["button"] for e in events} == {"brightness_down", "toggle"}
