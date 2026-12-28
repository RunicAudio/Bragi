# Bragi
# Created by Arthur Bélanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Bélanger, the creator and owner.
# Copyright (c) 2026 Arthur Bélanger. All rights reserved.
"""Play generated Vocal Trainer references through the shared synth service."""

from collections.abc import Callable

from domain.vocal_reference import VocalReference
from dsp.sample_player import PlaybackHandle, SamplePlayer


class VocalReferencePlayer:
    """Adapt vocal reference data to the application's shared SamplePlayer."""

    def __init__(self, sample_player: SamplePlayer | None = None) -> None:
        self.sample_player = (
            sample_player
            if sample_player is not None
            else SamplePlayer.get_shared_instance()
        )

    def play(
        self,
        reference: VocalReference,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle:
        """Queue a reference and report either successful or failed playback."""
        if not isinstance(reference, VocalReference):
            raise TypeError("reference must be a VocalReference.")
        callbacks = {}
        if on_complete is not None:
            callbacks["on_complete"] = on_complete
        if on_error is not None:
            callbacks["on_error"] = on_error
        if len(reference.target_midi_notes) == 1:
            return self.sample_player.play_midi_note(
                reference.target_midi_notes[0],
                duration_sec=reference.note_duration_seconds,
                **callbacks,
            )
        return self.sample_player.play_midi_sequence(
            list(reference.target_midi_notes),
            note_duration_sec=reference.note_duration_seconds,
            gap_sec=reference.gap_seconds,
            **callbacks,
        )

    @staticmethod
    def cancel(handle: PlaybackHandle) -> None:
        """Cancel this reference request without stopping shared audio output."""
        if not isinstance(handle, PlaybackHandle):
            raise TypeError("handle must be a PlaybackHandle.")
        handle.cancel()
