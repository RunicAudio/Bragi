# Bragi
# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# This project is shared publicly so students can help test it.
# It is not open-source software. Do not sell, reuse, or redistribute it
# without written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2026 Arthur Belanger. All rights reserved.
"""Play the piano notes used in Ear Training exercises."""

import logging
import queue
import threading
from collections.abc import Callable

import numpy as np
import sounddevice as sd

from domain.music_theory import PIANO_MAX_MIDI, PIANO_MIN_MIDI, MusicTheory
from dsp.adapters import DSPAdapterFactory, DefaultDSPAdapterFactory

logger = logging.getLogger("bragi.audio")


class PlaybackHandle:
    """Cancellation token for one queued SamplePlayer request.

    Cancellation prevents queued playback and suppresses callbacks for a request
    already in progress. It deliberately does not call sounddevice.stop(), which
    would interrupt unrelated users of the shared output service.
    """

    def __init__(self) -> None:
        self._cancelled = threading.Event()

    def cancel(self) -> None:
        """Cancel this request without stopping another shared playback."""
        self._cancelled.set()

    @property
    def is_cancelled(self) -> bool:
        """Whether this playback request has been cancelled."""
        return self._cancelled.is_set()


class SamplePlayer:
    """Render and serialize synthesized Ear Training playback."""

    _audio_lock = threading.Lock()
    _shared_instance: "SamplePlayer | None" = None
    _shared_instance_lock = threading.Lock()

    def __init__(
        self,
        sample_rate: int = 48000,
        adapter_factory: DSPAdapterFactory | None = None,
    ) -> None:
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool):
            raise ValueError("Sample rate must be an integer.")
        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive.")
        self.sample_rate = sample_rate
        self.adapter_factory = adapter_factory or DefaultDSPAdapterFactory()
        self._synth = self.adapter_factory.create_synthesizer(sample_rate)
        self._playback_queue: queue.Queue[
            tuple[
                np.ndarray,
                Callable[[], None] | None,
                Callable[[Exception], None] | None,
                PlaybackHandle,
            ]
        ] = queue.Queue()
        self._worker = threading.Thread(
            target=self._playback_worker,
            daemon=True,
            name="BragiSamplePlayer",
        )
        self._worker.start()

    @classmethod
    def get_shared_instance(
        cls,
        adapter_factory: DSPAdapterFactory | None = None,
    ) -> "SamplePlayer":
        """Return the application's shared synthesizer playback service."""
        with cls._shared_instance_lock:
            if cls._shared_instance is None:
                cls._shared_instance = cls(adapter_factory=adapter_factory)
            return cls._shared_instance

    def play_midi_note(
        self,
        midi_number: int,
        duration_sec: float = 1.0,
        level: float = 0.70,
        velocity: int = 96,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle:
        self._validate_midi_notes([midi_number])
        self._validate_playback_settings(duration_sec, level)
        return self._enqueue(
            self._render_midi_notes([midi_number], duration_sec, level, velocity),
            on_complete=on_complete,
            on_error=on_error,
        )

    def play_midi_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float = 1.2,
        level: float = 0.70,
        velocity: int = 96,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle | None:
        notes = list(midi_numbers)
        if not notes:
            return None
        self._validate_midi_notes(notes)
        self._validate_playback_settings(duration_sec, level)
        return self._enqueue(
            self._render_midi_notes(notes, duration_sec, level, velocity),
            on_complete=on_complete,
            on_error=on_error,
        )

    def play_melodic_interval(
        self,
        first_note: int,
        second_note: int,
        duration_sec: float = 0.65,
        gap_sec: float = 0.20,
        level: float = 0.70,
        velocity: int = 96,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle:
        return self.play_midi_sequence(
            [first_note, second_note],
            note_duration_sec=duration_sec,
            gap_sec=gap_sec,
            level=level,
            velocity=velocity,
            on_complete=on_complete,
            on_error=on_error,
        )

    def play_midi_sequence(
        self,
        midi_numbers: list[int],
        note_duration_sec: float = 0.65,
        gap_sec: float = 0.15,
        level: float = 0.70,
        velocity: int = 96,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle:
        notes = list(midi_numbers)
        if not notes:
            handle = PlaybackHandle()
            handle.cancel()
            return handle
        self._validate_midi_notes(notes)
        self._validate_playback_settings(note_duration_sec, level)
        if (
            not isinstance(gap_sec, (int, float))
            or isinstance(gap_sec, bool)
            or not np.isfinite(gap_sec)
            or gap_sec < 0
        ):
            raise ValueError("Gap duration must be a finite non-negative number.")
        self._validate_velocity(velocity)
        return self._enqueue(
            self._render_midi_sequence(
                notes, note_duration_sec, gap_sec, level, velocity
            ),
            on_complete=on_complete,
            on_error=on_error,
        )

    # Keep the earlier method names available for existing callers.
    def play_pitch_classes(
        self,
        pitch_classes: set[int],
        base_octave: int = 4,
        duration_sec: float = 1.2,
    ) -> None:
        if not pitch_classes:
            return
        if not isinstance(base_octave, int) or isinstance(base_octave, bool):
            raise ValueError("Base octave must be an integer.")
        notes = [(base_octave + 1) * 12 + pc for pc in pitch_classes]
        self.play_midi_notes(notes, duration_sec=duration_sec)

    def play_note(
        self,
        note_name: str,
        octave: int = 4,
        duration_sec: float = 1.0,
    ) -> None:
        pc = MusicTheory.note_to_pitch_class(note_name)
        if pc >= 0:
            self.play_midi_note((octave + 1) * 12 + pc, duration_sec=duration_sec)

    @staticmethod
    def _validate_midi_notes(midi_numbers: list[int]) -> None:
        for note in midi_numbers:
            if not isinstance(note, int) or isinstance(note, bool):
                raise ValueError("MIDI notes must be integers.")
            if not PIANO_MIN_MIDI <= note <= PIANO_MAX_MIDI:
                raise ValueError(
                    f"MIDI note must be between {PIANO_MIN_MIDI} and {PIANO_MAX_MIDI}."
                )

    @staticmethod
    def _validate_velocity(velocity: int) -> None:
        if (
            not isinstance(velocity, int)
            or isinstance(velocity, bool)
            or not 1 <= velocity <= 127
        ):
            raise ValueError("Velocity must be an integer from 1 to 127.")

    @classmethod
    def _validate_playback_settings(cls, duration_sec: float, level: float) -> None:
        if (
            not isinstance(duration_sec, (int, float))
            or isinstance(duration_sec, bool)
            or not np.isfinite(duration_sec)
            or duration_sec <= 0
        ):
            raise ValueError("Duration must be a finite positive number.")
        if (
            not isinstance(level, (int, float))
            or isinstance(level, bool)
            or not np.isfinite(level)
            or not 0 < level <= 1
        ):
            raise ValueError("Playback level must be greater than 0 and at most 1.")

    def _render_midi_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float,
        level: float,
        velocity: int = 96,
    ) -> np.ndarray:
        self._validate_velocity(velocity)
        return self._synth.render_notes(midi_numbers, duration_sec, level, velocity)

    def _render_midi_sequence(
        self,
        midi_numbers: list[int],
        note_duration_sec: float,
        gap_sec: float,
        level: float,
        velocity: int = 96,
    ) -> np.ndarray:
        buffers = []
        gap_samples = int(self.sample_rate * gap_sec)
        for index, note in enumerate(midi_numbers):
            buffers.append(
                self._render_midi_notes([note], note_duration_sec, level, velocity)
            )
            if gap_samples > 0 and index < len(midi_numbers) - 1:
                buffers.append(np.zeros(gap_samples, dtype=np.float32))
        return np.concatenate(buffers)

    def _enqueue(
        self,
        audio: np.ndarray,
        on_complete: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> PlaybackHandle:
        handle = PlaybackHandle()
        if audio.size:
            self._playback_queue.put((audio, on_complete, on_error, handle))
        else:
            handle.cancel()
        return handle

    def _playback_worker(self) -> None:
        while True:
            audio, on_complete, on_error, handle = self._playback_queue.get()
            playback_succeeded = False
            playback_error = None
            try:
                if not handle.is_cancelled:
                    with SamplePlayer._audio_lock:
                        if not handle.is_cancelled:
                            sd.play(audio, samplerate=self.sample_rate)
                            sd.wait()
                            playback_succeeded = True
            except Exception as err:
                playback_error = err
                logger.error("Audio playback error: %s", err)
            finally:
                if not handle.is_cancelled:
                    if playback_error is not None and on_error is not None:
                        try:
                            on_error(playback_error)
                        except Exception as err:
                            logger.error("Playback failure callback error: %s", err)
                    elif playback_succeeded and on_complete is not None:
                        try:
                            on_complete()
                        except Exception as err:
                            logger.error("Playback completion callback error: %s", err)
                self._playback_queue.task_done()
