"""
src/dsp/sample_player.py
========================
Thread-safe piano synthesizer supporting exact MIDI notes, melodic intervals,
harmonic intervals, chord voicings, and note sequences.

Playback is asynchronous and serialized through a background worker to
prevent overlapping sounddevice playback streams.
"""

import math
import queue
import threading
from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly

from domain.music_theory import (
    MusicTheory,
    PIANO_MIN_MIDI,
    PIANO_MAX_MIDI,
)
from dsp.sample_library.sample_instrument import SampleInstrument
from dsp.sample_library.sfz_parser import SfzParser


class SamplePlayer:
    """Sample-based piano playback with serialized audio output."""

    _audio_lock = threading.Lock()

    _DEFAULT_VELOCITY = 96
    _SAMPLE_RATE = 48000
    _END_FADE_MS = 5

    def __init__(
        self,
        sample_rate: int = 44100,
        instrument: SampleInstrument | None = None,
    ) -> None:
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool):
            raise ValueError("Sample rate must be an integer.")

        if sample_rate <= 0:
            raise ValueError("Sample rate must be positive.")

        self.sample_rate = sample_rate

        if instrument is not None:
            self.instrument = instrument
        else:
            sfz_path = (
                Path(__file__).resolve().parents[1]
                / "assets"
                / "audio"
                / "ear_training"
                / "piano"
                / "meta-piano.sfz"
            )

            mapping = SfzParser().parse(
                sfz_path,
                validate_samples=True,
            )

            self.instrument = SampleInstrument(mapping)

        self._playback_queue: queue.Queue[np.ndarray] = queue.Queue()

        self._worker = threading.Thread(
            target=self._playback_worker,
            daemon=True,
            name="BragiSamplePlayer",
        )
        self._worker.start()

    # ------------------------------------------------------------------
    # Public playback API
    # ------------------------------------------------------------------

    def play_midi_note(
        self,
        midi_number: int,
        duration_sec: float = 1.0,
        level: float = 0.70,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Asynchronously plays one exact MIDI note."""
        self._validate_midi_notes([midi_number])
        self._validate_playback_settings(duration_sec, level)
        self._validate_velocity(velocity)

        if velocity == self._DEFAULT_VELOCITY:
            audio = self._render_midi_notes(
                [midi_number],
                duration_sec,
                level,
            )
        else:
            audio = self._render_midi_notes(
                [midi_number],
                duration_sec,
                level,
                velocity=velocity,
            )

        self._enqueue(audio)


    def play_midi_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float = 1.2,
        level: float = 0.70,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Asynchronously plays multiple MIDI notes simultaneously."""
        notes = list(midi_numbers)

        if not notes:
            return

        self._validate_midi_notes(notes)
        self._validate_playback_settings(duration_sec, level)
        self._validate_velocity(velocity)

        if velocity == self._DEFAULT_VELOCITY:
            audio = self._render_midi_notes(
                notes,
                duration_sec,
                level,
            )
        else:
            audio = self._render_midi_notes(
                notes,
                duration_sec,
                level,
                velocity=velocity,
            )

        self._enqueue(audio)


    def play_melodic_interval(
        self,
        first_note: int,
        second_note: int,
        duration_sec: float = 0.65,
        gap_sec: float = 0.20,
        level: float = 0.70,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Asynchronously plays two MIDI notes sequentially."""

        if velocity == self._DEFAULT_VELOCITY:
            self.play_midi_sequence(
                [first_note, second_note],
                note_duration_sec=duration_sec,
                gap_sec=gap_sec,
                level=level,
            )
        else:
            self.play_midi_sequence(
                [first_note, second_note],
                note_duration_sec=duration_sec,
                gap_sec=gap_sec,
                level=level,
                velocity=velocity,
            )


    def play_midi_sequence(
        self,
        midi_numbers: list[int],
        note_duration_sec: float = 0.65,
        gap_sec: float = 0.15,
        level: float = 0.70,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Asynchronously plays a sequence of individual MIDI notes."""
        notes = list(midi_numbers)

        if not notes:
            return

        self._validate_midi_notes(notes)
        self._validate_playback_settings(note_duration_sec, level)
        self._validate_velocity(velocity)

        if (
            not isinstance(gap_sec, (int, float))
            or isinstance(gap_sec, bool)
            or not np.isfinite(gap_sec)
            or gap_sec < 0
        ):
            raise ValueError(
                "Gap duration must be a finite non-negative number."
            )

        if velocity == self._DEFAULT_VELOCITY:
            audio = self._render_midi_sequence(
                notes,
                note_duration_sec,
                gap_sec,
                level,
            )
        else:
            audio = self._render_midi_sequence(
                notes,
                note_duration_sec,
                gap_sec,
                level,
                velocity=velocity,
            )

        self._enqueue(audio)

    # ------------------------------------------------------------------
    # Backward-compatible API
    # ------------------------------------------------------------------

    def play_pitch_classes(
        self,
        pitch_classes: set[int],
        base_octave: int = 4,
        duration_sec: float = 1.2,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Preserves the original pitch-class chord playback interface."""

        if not pitch_classes:
            return

        if not isinstance(base_octave, int) or isinstance(base_octave, bool):
            raise ValueError("Base octave must be an integer.")

        midi_numbers = [
            (base_octave + 1) * 12 + pc
            for pc in pitch_classes
        ]

        if velocity == self._DEFAULT_VELOCITY:
            self.play_midi_notes(
                midi_numbers,
                duration_sec=duration_sec,
            )
        else:
            self.play_midi_notes(
                midi_numbers,
                duration_sec=duration_sec,
                velocity=velocity,
            )


    def play_note(
        self,
        note_name: str,
        octave: int = 4,
        duration_sec: float = 1.0,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> None:
        """Preserves the original note-name playback interface."""

        pc = MusicTheory.note_to_pitch_class(note_name)

        if pc >= 0:
            midi_number = (octave + 1) * 12 + pc

            if velocity == self._DEFAULT_VELOCITY:
                self.play_midi_note(
                    midi_number,
                    duration_sec=duration_sec,
                )
            else:
                self.play_midi_note(
                    midi_number,
                    duration_sec=duration_sec,
                    velocity=velocity,
                )

    # ------------------------------------------------------------------
    # MIDI validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_midi_notes(midi_numbers: list[int]) -> None:
        for midi_number in midi_numbers:
            if (
                not isinstance(midi_number, int)
                or isinstance(midi_number, bool)
            ):
                raise ValueError("MIDI notes must be integers.")

            if not PIANO_MIN_MIDI <= midi_number <= PIANO_MAX_MIDI:
                raise ValueError(
                    f"MIDI note must be between "
                    f"{PIANO_MIN_MIDI} and {PIANO_MAX_MIDI}."
                )

    @staticmethod
    def _validate_playback_settings(
        duration_sec: float,
        level: float,
    ) -> None:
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

    @staticmethod
    def _validate_velocity(velocity: int) -> None:
        """Validates MIDI velocity (1–127)."""

        if (
            not isinstance(velocity, int)
            or isinstance(velocity, bool)
            or not 1 <= velocity <= 127
        ):
            raise ValueError(
                "MIDI velocity must be an integer between 1 and 127."
            )

    # ------------------------------------------------------------------
    # Audio rendering
    # ------------------------------------------------------------------

    def _render_midi_notes(
        self,
        midi_numbers: list[int],
        duration_sec: float,
        level: float,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> np.ndarray:
        """Renders sample-based MIDI notes into a stereo audio buffer."""

        self._validate_velocity(velocity)

        num_samples = int(self.sample_rate * duration_sec)

        if num_samples <= 0:
            raise ValueError(
                "Duration is too short for the selected sample rate."
            )

        mixed_signal = np.zeros(
            (num_samples, 2),
            dtype=np.float64,
        )

        for midi_number in midi_numbers:
            selections = self.instrument.resolve(
                midi_number,
                velocity=velocity,
            )

            for selection in selections:
                sample = selection.sample
                source = sample.audio

                if source.ndim != 2 or source.shape[1] != 2:
                    raise ValueError(
                        f"Expected stereo piano sample for MIDI {midi_number}."
                    )

                source_rate = sample.sample_rate

                if source_rate <= 0:
                    raise ValueError("Invalid piano sample rate.")

                # Calculate the rational resampling ratio.
                common = math.gcd(source_rate, self.sample_rate)
                up = self.sample_rate // common
                down = source_rate // common

                # Read only enough source audio for the requested duration,
                # plus a small margin for the resampling filter.
                required_frames = math.ceil(
                    num_samples * down / up
                ) + 64

                source_segment = source[:required_frames]

                if source_rate != self.sample_rate:
                    rendered = resample_poly(
                        source_segment,
                        up,
                        down,
                        axis=0,
                    )
                else:
                    rendered = source_segment

                # Keep the exact requested playback duration.
                if len(rendered) < num_samples:
                    padding = np.zeros(
                        (num_samples - len(rendered), 2),
                        dtype=np.float64,
                    )

                    rendered = np.concatenate(
                        (rendered, padding),
                        axis=0,
                    )

                rendered = rendered[:num_samples]

                mixed_signal += (
                    rendered.astype(np.float64, copy=False)
                    * selection.gain
                )

        # Apply master gain without boosting quiet recordings.
        mixed_signal *= level

        # Prevent simultaneous notes from exceeding the requested
        # output ceiling. This only reduces gain when necessary.
        peak = float(np.max(np.abs(mixed_signal)))

        if peak > level:
            mixed_signal *= level / peak

        # Apply a short fade at the end to prevent playback clicks.
        fade_samples = min(
            num_samples,
            max(1, int(self.sample_rate * self._END_FADE_MS / 1000)),
        )

        fade = np.linspace(
            1.0,
            0.0,
            fade_samples,
            dtype=np.float64,
        )

        mixed_signal[-fade_samples:] *= fade[:, np.newaxis]

        return mixed_signal.astype(np.float32)

    def _render_midi_sequence(
        self,
        midi_numbers: list[int],
        note_duration_sec: float,
        gap_sec: float,
        level: float,
        velocity: int = _DEFAULT_VELOCITY,
    ) -> np.ndarray:
        """Renders individual notes separated by stereo silence."""

        self._validate_velocity(velocity)

        note_buffers = []

        gap_samples = int(self.sample_rate * gap_sec)

        for index, midi_number in enumerate(midi_numbers):
            note_buffer = self._render_midi_notes(
                [midi_number],
                note_duration_sec,
                level,
                velocity=velocity,
            )

            note_buffers.append(note_buffer)

            if gap_samples > 0 and index < len(midi_numbers) - 1:
                note_buffers.append(
                    np.zeros(
                        (gap_samples, 2),
                        dtype=np.float32,
                    )
                )

        if not note_buffers:
            return np.empty((0, 2), dtype=np.float32)

        return np.concatenate(note_buffers, axis=0)

    # ------------------------------------------------------------------
    # Serialized playback
    # ------------------------------------------------------------------

    def _enqueue(self, audio: np.ndarray) -> None:
        """Adds a rendered buffer to the playback queue."""
        if audio.size:
            self._playback_queue.put(audio)

    def _playback_worker(self) -> None:
        """Processes queued buffers sequentially."""
        while True:
            audio = self._playback_queue.get()

            try:
                with SamplePlayer._audio_lock:
                    sd.play(
                        audio,
                        samplerate=self.sample_rate,
                    )
                    sd.wait()

            except Exception as err:
                print(f"[SamplePlayer] Audio playback error: {err}")

            finally:
                self._playback_queue.task_done()
