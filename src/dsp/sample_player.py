"""
Thread-safe electric-piano playback for Ear Training.

The public SamplePlayer name is retained for compatibility with existing
EarTrainingSession callers. Audio is synthesized at runtime; no sample
library, SFZ mapping, or WAV assets are required.
"""
import queue
import threading

import numpy as np
import sounddevice as sd

from domain.music_theory import MusicTheory, PIANO_MIN_MIDI, PIANO_MAX_MIDI
from dsp.electric_piano_synth import ElectricPianoSynth


class SamplePlayer:
    """Asynchronous MIDI playback backed by the Rhodes-style synthesizer."""

    _audio_lock = threading.Lock()
    _DEFAULT_VELOCITY = 96

    def __init__(self, sample_rate: int = 48000, instrument=None) -> None:
        if not isinstance(sample_rate, int) or isinstance(sample_rate, bool) or sample_rate <= 0:
            raise ValueError("Sample rate must be a positive integer.")
        if instrument is not None:
            raise ValueError("External sample instruments are no longer supported.")
        self.sample_rate = sample_rate
        self.synth = ElectricPianoSynth(sample_rate)
        self._playback_queue: queue.Queue[np.ndarray] = queue.Queue()
        self._worker = threading.Thread(
            target=self._playback_worker, daemon=True, name="BragiElectricPiano"
        )
        self._worker.start()

    @staticmethod
    def _validate_midi_notes(midi_numbers: list[int]) -> None:
        for note in midi_numbers:
            if not isinstance(note, int) or isinstance(note, bool) or not PIANO_MIN_MIDI <= note <= PIANO_MAX_MIDI:
                raise ValueError(f"MIDI note must be an integer between {PIANO_MIN_MIDI} and {PIANO_MAX_MIDI}.")

    @staticmethod
    def _validate_playback_settings(duration_sec: float, level: float) -> None:
        if not isinstance(duration_sec, (int, float)) or isinstance(duration_sec, bool) or not np.isfinite(duration_sec) or duration_sec <= 0:
            raise ValueError("Duration must be a finite positive number.")
        if not isinstance(level, (int, float)) or isinstance(level, bool) or not np.isfinite(level) or not 0 < level <= 1:
            raise ValueError("Playback level must be greater than 0 and at most 1.")

    @staticmethod
    def _validate_velocity(velocity: int) -> None:
        if not isinstance(velocity, int) or isinstance(velocity, bool) or not 1 <= velocity <= 127:
            raise ValueError("MIDI velocity must be an integer between 1 and 127.")

    def play_midi_note(self, midi_number: int, duration_sec: float = 1.0, level: float = 0.70, velocity: int = _DEFAULT_VELOCITY) -> None:
        self._validate_midi_notes([midi_number])
        self._validate_playback_settings(duration_sec, level)
        self._validate_velocity(velocity)
        self._enqueue(self._render_midi_notes([midi_number], duration_sec, level, velocity))

    def play_midi_notes(self, midi_numbers: list[int], duration_sec: float = 1.2, level: float = 0.70, velocity: int = _DEFAULT_VELOCITY) -> None:
        notes = list(midi_numbers)
        if not notes:
            return
        self._validate_midi_notes(notes)
        self._validate_playback_settings(duration_sec, level)
        self._validate_velocity(velocity)
        self._enqueue(self._render_midi_notes(notes, duration_sec, level, velocity))

    def play_melodic_interval(self, first_note: int, second_note: int, duration_sec: float = 0.65, gap_sec: float = 0.20, level: float = 0.70, velocity: int = _DEFAULT_VELOCITY) -> None:
        self.play_midi_sequence([first_note, second_note], duration_sec, gap_sec, level, velocity)

    def play_midi_sequence(self, midi_numbers: list[int], note_duration_sec: float = 0.65, gap_sec: float = 0.15, level: float = 0.70, velocity: int = _DEFAULT_VELOCITY) -> None:
        notes = list(midi_numbers)
        if not notes:
            return
        self._validate_midi_notes(notes)
        self._validate_playback_settings(note_duration_sec, level)
        self._validate_velocity(velocity)
        if not isinstance(gap_sec, (int, float)) or isinstance(gap_sec, bool) or not np.isfinite(gap_sec) or gap_sec < 0:
            raise ValueError("Gap duration must be a finite non-negative number.")
        buffers = []
        gap = int(self.sample_rate * gap_sec)
        for index, note in enumerate(notes):
            buffers.append(self._render_midi_notes([note], note_duration_sec, level, velocity))
            if gap and index < len(notes) - 1:
                buffers.append(np.zeros((gap, 2), dtype=np.float32))
        self._enqueue(np.concatenate(buffers, axis=0))

    def play_pitch_classes(self, pitch_classes: set[int], base_octave: int = 4, duration_sec: float = 1.2, velocity: int = _DEFAULT_VELOCITY) -> None:
        if not pitch_classes:
            return
        if not isinstance(base_octave, int) or isinstance(base_octave, bool):
            raise ValueError("Base octave must be an integer.")
        self.play_midi_notes([(base_octave + 1) * 12 + pc for pc in pitch_classes], duration_sec, velocity=velocity)

    def play_note(self, note_name: str, octave: int = 4, duration_sec: float = 1.0, velocity: int = _DEFAULT_VELOCITY) -> None:
        pc = MusicTheory.note_to_pitch_class(note_name)
        if pc >= 0:
            self.play_midi_note((octave + 1) * 12 + pc, duration_sec, velocity=velocity)

    def _render_midi_notes(self, midi_numbers: list[int], duration_sec: float, level: float, velocity: int = _DEFAULT_VELOCITY) -> np.ndarray:
        self._validate_midi_notes(midi_numbers)
        self._validate_playback_settings(duration_sec, level)
        self._validate_velocity(velocity)
        return self.synth.render_chord(midi_numbers, duration_sec, velocity, level)

    def _render_midi_sequence(self, midi_numbers: list[int], note_duration_sec: float, gap_sec: float, level: float, velocity: int = _DEFAULT_VELOCITY) -> np.ndarray:
        if not midi_numbers:
            return np.empty((0, 2), dtype=np.float32)
        self._validate_midi_notes(midi_numbers)
        self._validate_playback_settings(note_duration_sec, level)
        self._validate_velocity(velocity)
        if not isinstance(gap_sec, (int, float)) or isinstance(gap_sec, bool) or not np.isfinite(gap_sec) or gap_sec < 0:
            raise ValueError("Gap duration must be a finite non-negative number.")
        gap = int(self.sample_rate * gap_sec)
        parts = []
        for index, note in enumerate(midi_numbers):
            parts.append(self._render_midi_notes([note], note_duration_sec, level, velocity))
            if gap and index < len(midi_numbers) - 1:
                parts.append(np.zeros((gap, 2), dtype=np.float32))
        return np.concatenate(parts, axis=0)

    def _enqueue(self, audio: np.ndarray) -> None:
        if audio.size:
            self._playback_queue.put(audio)

    def _playback_worker(self) -> None:
        while True:
            audio = self._playback_queue.get()
            try:
                with SamplePlayer._audio_lock:
                    sd.play(audio, samplerate=self.sample_rate)
                    sd.wait()
            except Exception as err:
                print(f"[ElectricPiano] Audio playback error: {err}")
            finally:
                self._playback_queue.task_done()
