"""Pitch acceptance tolerances used by training features."""

from core.app_state import LivePitch

TRAINER_PITCH_TOLERANCE_CENTS = 12.0


def is_trainer_note_acceptable(
    live_pitch: LivePitch,
    target_midi_number: int,
) -> bool:
    """Return whether a detected pitch matches a Trainer single-note target."""
    return (
        not live_pitch.is_silent
        and live_pitch.midi_number == target_midi_number
        and abs(live_pitch.cents_deviation)
        <= TRAINER_PITCH_TOLERANCE_CENTS
    )
