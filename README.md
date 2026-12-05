<p align="center">
  <img src="src/assets/icons/bragi-icon-256x256.png" alt="BRAGI Logo" width="300"/>
</p>

# BRAGI

**Train your ear. Understand every chord. Build a stronger fretboard.**

**Project version:** 0.2.0 · **Release channel:** Beta

BRAGI is a desktop music-practice application for guitarists and other fretted-string players. It brings live instrument input, pitch detection, note and chord exercises, ear training, music-theory explanations, configurable instrument tunings, and player-specific progress tracking into one application.

BRAGI is built with Python and Flet. Its audio pipeline uses SoundDevice/PortAudio, NumPy, and SciPy-compatible numerical processing. Music theory, application state, and local persistence are separated into dedicated modules.

## What BRAGI Does

BRAGI is designed around a practice loop:

1. Receive a note or chord target.
2. Play the target through an audio interface or supported microphone input.
3. Get live pitch feedback and automatic exercise evaluation.
4. Open a modal for a theory hint to understand the chord's construction.
5. Track practice accuracy, XP, achievements, and challenge progress.

It is an audio-based practice and learning tool. It does not currently identify a complete guitar fingering, fretboard position, inversion, or exact string-by-string voicing from a recording.

## Features

### Home and Navigation

- Home screen with a central BRAGI hub and four nav buttons for Trainer, Tuner, Ear Training, and Analytics.
- Header nav remains available throughout the app.
- Clicking the BRAGI logo in the header returns to Home.
- Each main view has its own background image.

### Live Instrument Trainer

The Trainer provides three exercise modes:

- **Single Note:** receive a note and string target, play it, and advance when the detected pitch matches the note and octave, tuning checks for the configured hold duration.
- **Strummed Chord:** strum a chord and let BRAGI compare detected pitch classes with the target chord.
- **Arpeggio Chord:** pick through a chord. BRAGI accumulates detected pitch classes over a rolling 2.5-second window and checks for the required chord tones.

The Trainer also includes:

- Target skipping.
- Adjustable auto-advance hold timing.
- Live pitch feedback.
- Instrument-aware string numbering and tuning labels.
- Contextual chord-theory hints.

### Chord Theory and Hint Dialog

The Hint & Theory dialog provides progressive guidance for the current chord target:

- Reveal hints in three steps before displaying the full explanation.
- Inspect the chord root and quality.
- Review the chord formula, such as 1–b3–5.
- See correctly spelled chord-tone names and interval names.
- Review reference-scale degrees where defined.

The theory layer separates diatonic interval spelling from chromatic semitone distance. It supports enharmonic spellings and helps distinguish notes that sound the same but have different theoretical spellings.

### Chromatic Tuner and Pitch Detection

The tuner displays:

- Detected note name.
- Estimated frequency.
- Cents deviation from the nearest equal-tempered pitch.
- In-tune feedback.
- A visual tuning indicator.

The live pitch tracker uses autocorrelation, peak selection, and parabolic interpolation. The Tuner and Single Note Trainer share the same live pitch state.

### Chord and Pitch-Class Analysis

A separate FFT-based chromagram analyzer maps spectral energy into the 12 pitch classes. A short multi-frame history and harmonic attenuation help identify candidate pitch classes for strummed-chord practice. The audio engine also maintains the rolling pitch-class history used by arpeggio practice.

### Ear Training

BRAGI includes a dedicated, session-driven Ear Training suite with four progressive difficulty levels. Exercises use MIDI-based note generation and playback, with questions generated independently of the live guitar-input and pitch-detection pipeline.

#### Level 1 – Foundations

Introduces fundamental pitch, interval, and chord-quality recognition. Foundations is designed to help new players develop basic listening familiarity before progressing to larger sets of answer choices.

The level includes three exercises:

- **Single Pitch:** identify the pitch class of a played note.
- **Melodic Intervals:** identify basic intervals played sequentially, ascending or descending.
- **Chord Quality:** distinguish major, minor, diminished, and suspended-fourth triads.

##### Introductory Answer Choices

To make the initial learning experience more approachable, Single Pitch and Melodic Intervals begin with a simplified multiple-choice format containing four answer options.

- The correct answer is always included.
- Three additional options are selected as distractors.
- After 25 completed questions in an individual exercise, the full answer set becomes available automatically.
- Progress is tracked independently for each exercise and player.
- The transition happens regardless of accuracy; it is intended as an introduction, not a mastery requirement.

Chord Quality already uses four answer options and retains its existing format.

The interval curriculum includes:
- Unison
- Minor second
- Major second
- Minor third
- Major third
- Perfect fourth
- Perfect fifth
- Octave

#### Level 2 – Intermediate

Expands pitch recognition and introduces more advanced interval and chord exercises.

- **Single Note:** identify the exact note, including its octave.
- **Melodic Interval:** identify all 13 supported intervals within an octave, including the tritone.
- **Harmonic Interval:** identify two notes played simultaneously.
- **Chord Quality:** distinguish eight chord qualities.

The supported chord qualities are:
- Major
- Minor
- Diminished
- Suspended second
- Suspended fourth
- Dominant seventh
- Major seventh
- Minor seventh

#### Level 3 – Advanced

Level 3 expands ear-training recognition through more complex intervals, chord structures, voicings, and registers.

Implemented exercises:

- **Interval Identification:** identify intervals with starting-note recognition.
- **Compound Interval Identification:** recognize intervals extending beyond one octave.
- **Chord Identification:** identify a chord's root and quality across three voicings.
- **Chord Inversions:** identify root position, first inversion, and second inversion for major, minor, and diminished triads.

Chord identification supports three voicing structures:

- Close
- Open
- Spread

The Level 3 interval and chord exercises use an expanded MIDI register of 36–96 (C2–C7).

#### Level 4 – Active Recall

Level 4 removes multiple-choice assistance and requires users to recall and enter answers directly.

Implemented exercises:

- **Note Recall:** enter the exact note name, including octave.
- **Interval Recall:** enter the starting note and interval name.
- **Chord Recall:** enter the chord root and quality.
- **Inversion Recall:** enter the chord quality and inversion.
- **Compound Interval Recall:** enter the complete compound interval name.

Active Recall uses typed responses rather than selectable answer options. Answers are validated against the generated question, with support for accepted musical terminology and aliases.

A built-in answer guide explains the required response format for each exercise.

Level 4 is designed to test independent musical recognition without visible answer choices or hints.

#### Session Management and Progression

The Ear Training session controller manages:

- Level and exercise selection.
- Question generation and audio playback.
- Multiple-choice and typed-answer validation.
- Question replay and replay-count tracking.
- Response-time measurement.
- Correct and incorrect answer feedback.
- Player-specific progression and level tracking.

Progression milestones are based on performance across 20 attempts at the current level. A minimum of 16 correct answers (80%) is required to unlock the next level.

**Beta access:** All four levels are currently selectable, regardless of milestone progress. This allows testers to evaluate the complete Ear Training curriculum without having to unlock each level sequentially. Progression statistics and milestone tracking remain active.

**Planned production behavior:** Level access will return to milestone-based unlocking, requiring users to demonstrate sufficient accuracy before progressing to the next level.

Each player's Ear Training progress and attempt history are stored independently in SQLite.

#### Sample-Based Audio and Musical Range

The Ear Training player now uses a mapped sampled-piano instrument rather than generated sine-wave tones.

- **Full piano range:** the Meta Piano SFZ mapping covers all 88 MIDI keys, A0 (MIDI 21) through C8 (MIDI 108).
- **Velocity layers:** each key has four recorded velocity layers. MIDI velocity selects the appropriate layer, and equal-power crossfades blend adjacent layers.
- **Recorded audio:** the instrument uses stereo WAV samples at 48 kHz. The player resamples samples when the configured output rate differs.
- **SFZ mapping:** a dedicated parser resolves global, group, and region settings and validates sample paths and key/velocity mappings.
- **Sample loading and caching:** WAV files are decoded and validated by SoundFile. A thread-safe, memory-limited LRU cache limits decoded sample storage to 256 MiB.
- **Playback engine:** SamplePlayer renders individual notes, simultaneous chord tones, and melodic sequences; mixes stereo audio; applies output limiting and a short end fade; and serializes playback through a background worker.

The current mapped instrument is a piano. Additional sampled instrument libraries and selectable instrument timbres are future development goals.

Playback was manually checked across all four Ear Training levels. Automated tests cover SFZ parsing, sample loading, cache behavior, MIDI/velocity mapping, sample rendering, and playback queue behavior.
#### Analytics

The database supports Ear Training attempt history and aggregate analytics, including:
- Overall accuracy.
- Exercise-specific performance.
- Interval and chord-quality performance.
- Note and root identification.
- Response times.
- Replay frequency.

Dedicated Ear Training analytics presentation within the UI remains under development.

### Instruments and Custom Tunings

The instrument configuration system currently supports:

- Guitar
- Bass
- Ukulele
- Baritone ukulele
- Banjo

Each instrument has a standard tuning configuration. Players can also configure custom string counts and individual string note/octave assignments, within the supported 1–12 string range.

Instrument and tuning configurations are saved separately for each player. The Trainer uses the active configuration when displaying string targets and selecting string numbers.

### Player Profiles and Progression

Multiple named player profiles can be used on the same installation. Each player has independent:

- XP and level.
- Practice-attempt history and analytics.
- Consecutive-correct-answer streak.
- Unlocked badges.
- Hero Boss challenge progress.
- Instrument and tuning configuration.

The Players dialog supports creating, switching, renaming, resetting, and deleting profiles. Resetting clears the selected player's progress while retaining the profile and its instrument configuration. Deleting a player removes that player's associated records; the last remaining player cannot be deleted. Deleting the active player switches the app to another remaining profile.

The original single-player database is migrated into the initial Player 1 profile.

### Analytics

The Analytics view reports practice totals and progression, including:

- Total attempts and accuracy.
- Average response time.
- XP and level.
- Unlocked badges.
- Hero Boss challenge progress.

The Hero Boss challenge tracks consecutive note, chord, and arpeggio successes against its response-time requirement.

There are 40 badge definitions across the application categories. Unlock evaluation is currently implemented for a subset of those definitions; the full catalog does not mean every badge condition is active.

**Streak terminology:** the stored streak is a count of consecutive correct answers. It is not a calendar-based daily practice streak. The current Analytics screen still labels this value as “days”; that display label is inaccurate.

## Supported Musical Scope

Current theory and practice content includes:

- Chromatic note names, including sharp, flat, enharmonic, and Unicode accidental spellings.
- Major, minor, diminished, suspended, and seventh-chord theory and recognition.
- Single-note targets and pitch-class matching for strummed chords.
- Arpeggiated chord-tone accumulation.
- Four fully implemented Ear Training levels: Foundations, Intermediate, Advanced, and Active Recall.
- Melodic and harmonic interval recognition, including compound intervals.
- Chord identification using close, open, and spread voicings.
- Major, minor, and diminished triad inversion recognition.
- Typed-answer validation across all five Active Recall exercises.
- MIDI-based note generation across the standard 88-key piano range.
- Expanded Level 3 musical register from MIDI 36 (C2) through MIDI 96 (C7).

BRAGI does not yet validate a specific fretboard position, complete guitar voicing, string assignment, note order in an arpeggio, or rhythmic accuracy. Chord inversion recognition is currently limited to ear-training exercises.

## Platform and Release Status

The project version declared in `pyproject.toml` is **0.2.0**. Bragi is in the Beta testing phase; release tags use the `v0.2.0-beta.N` format.

### Windows packaging

The current Windows packaging route is **`flet pack`**, which packages the Flet application through PyInstaller. This is distinct from `flet build`: it does not invoke the Flutter application-build process or require Flutter packages from `pub.dev`.

A local Windows one-folder bundle was generated successfully with:

- Python 3.14.8
- Flet 1.0.4
- PyInstaller 6.22.3

The generated layout is `dist/Bragi/`, containing `Bragi.exe`, the `_internal/` runtime directory, and the bundled application assets. The successful packaging run confirms that the bundle was created; final launch and feature verification of the packaged executable is still required before distribution.

### Automated release workflow

The checked-in `.github/workflows/build.yml` has **not yet been migrated** to the working PyInstaller packaging route. It still invokes `flet build windows`, so the workflow does not yet represent a verified release pipeline. The workflow and installer configuration must be updated and tested before relying on a tag push to publish release assets.

Only the local Windows bundle-generation step has been verified. Automated Windows installer creation, portable archive creation, and Linux/macOS packages are not yet verified for the current release process. Do not assume that an artifact is available until it appears in the GitHub Release assets.

### Other platform limitations

Audio-device discovery is currently Windows-oriented: the preferred device list searches for Windows WASAPI and WDM-KS endpoints, including HeadRush and common Windows audio devices. The audio engine can fall back to the system default input, but generic device enumeration and selection have not yet been generalized across operating systems.

Android and iOS packages are not currently supported. Mobile distribution requires additional platform-specific audio capture and packaging work.
## Technology

| Technology | Role |
|---|---|
| Python 3.10+ | Application language and development runtime |
| Flet 1.0.4 | Desktop UI and event handling |
| NumPy | Audio buffers and numerical analysis |
| SciPy | Scientific-computing dependency |
| SoundDevice / PortAudio | Audio input and audio output through PortAudio |
| SoundFile | WAV decoding and sample metadata |
| SFZ parser | Piano key mapping, velocity layers, and crossfade regions |
| Pydantic | Typed data models and validation |
| SQLite | Local player profiles, practice history, and progression |
| pytest | Automated tests |
| setuptools | Package and editable-install configuration |
| PyInstaller via `flet pack` | Windows one-folder desktop packaging |
| Inno Setup | Windows installer generation; installer configuration still needs migration to the current PyInstaller output |

Runtime dependencies and Flet packaging metadata are declared in `pyproject.toml`.

## Project Structure

The following tree shows the main application and release files on the current `main` branch. Generated build output, local environments, and user data are excluded.

```text
BRAGI/
├── .github/
│   └── workflows/
│       └── build.yml
├── installer.iss
├── src/
│   ├── assets/
│   │   ├── analytic_bg.png
│   │   ├── ear_trainer_bg.png
│   │   ├── home_bg.png
│   │   ├── trainer_bg.png
│   │   ├── tuner_bg.png
│   │   ├── audio/
│   │   │   └── ear_training/
│   │   │       └── piano/
│   │   │           ├── meta-piano.sfz
│   │   │           └── INSPiano_Vel*.wav
│   │   ├── icons/
│   │   │   ├── bragi-icon-32x32.png
│   │   │   ├── bragi-icon-64x64.png
│   │   │   ├── bragi-icon-128x128.png
│   │   │   ├── bragi-icon-256x256.png
│   │   │   └── bragi.ico
│   │   ├── icon.png
│   │   ├── icon_windows.ico
│   │   ├── generate_icons.py
│   │   └── release-description.md
│   ├── main.py
│   ├── core/
│   │   ├── app_state.py
│   │   └── ear_training_session.py
│   ├── domain/
│   │   ├── chord_definitions.py
│   │   ├── chord_theory.py
│   │   ├── ear_training_engine.py
│   │   ├── gamification_policy.py
│   │   ├── instrument_definitions.py
│   │   ├── music_theory.py
│   │   ├── note_spelling.py
│   │   └── scale_definitions.py
│   ├── dsp/
│   │   ├── audio_engine.py
│   │   ├── chromagram.py
│   │   ├── pitch_tracker.py
│   │   ├── sample_player.py
│   │   └── sample_library/
│   │       ├── sample_cache.py
│   │       ├── sample_instrument.py
│   │       ├── sample_loader.py
│   │       └── sfz_parser.py
│   ├── storage/
│   │   ├── db_manager.py
│   │   └── path_utils.py
│   └── ui/
│       ├── app_shell.py
│       ├── components/
│       │   ├── header_nav.py
│       │   └── modals/
│       │       ├── active_recall_help_modal.py
│       │       ├── device_modal.py
│       │       ├── filter_modal.py
│       │       ├── hint_modal.py
│       │       ├── instrument_modal.py
│       │       ├── player_modal.py
│       │       └── timing_modal.py
│       └── views/
│           ├── analytics_view.py
│           ├── ear_training_view.py
│           ├── home_view.py
│           ├── trainer_view.py
│           └── tuner_view.py
├── tests/
│   ├── fixtures/
│   │   └── real_guitar/
│   │       └── low_e2.wav
│   ├── test_app_state.py
│   ├── test_audio_engine.py
│   ├── test_chord_definitions.py
│   ├── test_chord_theory.py
│   ├── test_db_manager.py
│   ├── test_ear_training_engine.py
│   ├── test_ear_training_session.py
│   ├── test_gamification_policy.py
│   ├── test_instrument_definitions.py
│   ├── test_music_theory.py
│   ├── test_note_spelling.py
│   ├── test_pitch_tracker.py
│   ├── test_scale_definitions.py
│   ├── test_sample_player.py
│   ├── test_sample_cache.py
│   ├── test_sample_instrument.py
│   ├── test_sample_loader.py
│   └── test_sfz_parser.py
├── analyze_guitar_test.py
├── record_guitar_test.py
├── pyproject.toml
├── .gitignore
└── README.md
```

### Source Responsibilities

| Area | Responsibility |
|---|---|
| `src/main.py` | Application entry point; initializes shared state, views, UI shell, and audio engine. |
| `src/core/` | Shared application state, view selection, live pitch state, player switching, and progression events. |
| `src/domain/` | Music theory, chord and scale definitions, note spelling, instrument configurations, and gamification rules. |
| `src/dsp/` | Audio-device management, capture and processing pipeline, pitch tracking, chromagram analysis, SFZ parsing, WAV sample loading and caching, velocity-layer selection, and sample-based playback. |
| `src/storage/` | SQLite access, multi-player persistence, schema migration, and platform-specific application-data paths. |
| `src/ui/` | Flet application shell, navigation, feature views, and reusable dialogs. |
| `src/assets/` | Application icons, logo assets, per-view backgrounds, and the SFZ-mapped piano WAV library used by Ear Training. |
| `tests/` | Automated tests for application state, audio processing, theory, storage, instruments, and progression rules. |
| Root diagnostic scripts | Manual audio recording and guitar pitch-analysis utilities. |

## How the Application Works

### Audio Processing

The live audio path is separated from the Flet interface:

```text
Audio Input Device
       |
       v
SoundDevice / PortAudio
       |
       v
Audio Callback
       |
       v
Bounded Audio Queue
       |
       v
Background DSP Worker
       |
       +--------------------------+
       |                          |
       v                          v
Autocorrelation Pitch        FFT Chromagram
Tracker                      Analyzer
       |                          |
       v                          v
Live Note / Cents             Active Pitch Classes
       |                          |
       +-------------+------------+
                     |
                     v
                 AppState
                     |
                     v
                Flet UI Views
```

The PortAudio callback copies incoming samples into a bounded queue. A background worker maintains the rolling analysis buffer and runs pitch and chromagram analysis. Pitch updates are dispatched to the Flet event loop; the main DSP calculations are kept out of the audio callback.

Ear Training uses a separate output path: MIDI notes and velocity are resolved through the Meta Piano SFZ map, decoded WAV samples are retrieved from the bounded cache, and SamplePlayer renders and queues the resulting stereo audio for serialized PortAudio playback.

### Application State and Persistence

`AppState` holds the active view, trainer mode, target information, live pitch result, timing preference, active player, instrument configuration, and progression state. Views subscribe to state notifications and refresh when relevant values change.

`DatabaseManager` stores player-scoped profiles, practice attempts, unlocked badges, Hero Boss progress, and instrument configurations in SQLite. Database migrations preserve legacy single-player progress when upgrading to the multi-player schema.

## Development Setup

### Requirements

- Python 3.10 or newer.
- Git.
- An audio input device for live Trainer and Tuner features.
- A supported local audio backend. PortAudio availability and device behavior depend on the operating system and installed drivers.

### 1. Clone the Repository

```bash
git clone https://github.com/RunicAudio/Bragi.git
cd Bragi
```

### 2. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install BRAGI and Its Dependencies

From the repository root:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
```

On Linux, SoundDevice may require PortAudio packages or development libraries supplied by the distribution.

## Running BRAGI

Run the application from the repository root:

```bash
python src/main.py
```

The application initializes its shared state and views, then starts the audio engine. Connect and configure an input device before using live-input exercises.

## Audio Setup

1. Connect your instrument to an audio interface or supported audio input.
2. Ensure the interface and its driver are available to the operating system.
3. Launch BRAGI.
4. Open the audio-input device control in the header.
5. Select an input device when it appears in the list.
6. Play a note and verify that the live input level and pitch display respond.

### Suggested Starting Configuration

| Setting | Starting point |
|---|---|
| Sample rate | Use the input device's native rate; 48 kHz is a suitable common setting. |
| Input | A direct instrument input or clean interface line/instrument input. |
| Input level | Strong enough for reliable analysis without clipping. |
| Signal | Prefer a clean, relatively noise-free signal for pitch exercises. |

BRAGI requests mono input for its current live-analysis stream. The audio engine queries the selected device's default sample rate and tries that rate before attempting the alternate common rate.

## Tests

BRAGI uses pytest for automated regression testing.

Run the complete test suite from the repository root:

```powershell
pytest -q
```

Run an individual test module when working on a specific component:

```powershell
pytest -q tests/test_ear_training_engine.py
pytest -q tests/test_ear_training_session.py
pytest -q tests/test_db_manager.py
pytest -q tests/test_pitch_tracker.py
```

The real-guitar fixture at `tests/fixtures/real_guitar/low_e2.wav` supports testing against a recorded instrument signal. The root-level `record_guitar_test.py` and `analyze_guitar_test.py` scripts are manual diagnostic tools and are not part of the automated pytest suite.

### Current Beta Testing Phase

BRAGI is currently undergoing functional and usability testing before its first stable production release.

The completed Ear Training curriculum is included in this testing phase. Testing focuses on:

- Verifying question generation across all four difficulty levels.
- Checking interval, chord, inversion, and note recognition.
- Validating typed answers and accepted musical aliases in Active Recall.
- Confirming that answer formats and help instructions are clear.
- Checking sample-based piano playback, question replay, and response feedback across all four levels.
- Verifying SFZ mapping, velocity-layer selection, sample loading, and cache behavior.
- Verifying XP, accuracy, response-time tracking, and progression.
- Confirming that player-specific progress persists correctly in SQLite.
- Checking that changes do not introduce regressions elsewhere in the application.

Beta access currently allows testers to select every Ear Training level. This makes it possible to evaluate the complete curriculum without first satisfying progression milestones.

Automated tests verify application logic and expected behavior, but they do not replace manual testing of the actual application. UI behavior, audio playback, usability, and real-world exercise difficulty must also be evaluated during the Beta phase.

**Latest verified full regression result:** 1,274 tests passed on December 5, 2026.

The test count may change as new features and fixes are introduced. The full test suite should be run after significant changes and before publishing a release.

The GitHub release workflow runs the full pytest suite before attempting to package the Windows application.

## Local Data

BRAGI stores player profiles, XP, practice history, unlocked badges, Hero Boss progress, and instrument configurations in a local SQLite database. The database path is managed by `src/storage/path_utils.py`.

| Platform | Application data directory |
|---|---|
| Windows | `%USERPROFILE%\AppData\Roaming\Bragi` (normally `%APPDATA%\Bragi`) |
| macOS | `~/Library/Application Support/Bragi` |
| Linux / other Unix | `~/.config/Bragi` |

The default database filename is `bragi_progress.db`. Local databases and user data should not be committed to the repository.

## Current Capabilities and Known Limitations

The following describes the implementation on `main`, rather than intended future behavior:

- **Single-note validation:** the Trainer displays the target string and note and checks the detected pitch/in-tune state. It does not independently confirm the physical string that produced the sound.
- **Continuous pitch analysis:** the pitch tracker analyzes rolling audio frames. A dedicated note-onset detector and robust idle-noise rejection are not yet implemented.
- **Chord recognition:** strummed-chord validation checks target pitch classes. It does not identify a complete guitar voicing, inversion, string assignment, or fret position.
- **Arpeggio recognition:** arpeggio mode checks accumulated pitch classes over a 2.5-second window. It does not yet validate note order, rhythmic accuracy, or a specific voicing.
- **Ear-training scope:** All four levels are implemented, including foundational pitch and interval recognition, harmonic intervals, chord qualities, compound intervals, chord voicings, inversions, and typed-answer Active Recall. The curriculum is undergoing Beta usability and functional testing.
- **Ear-training analytics:** attempt logging, progress persistence, and aggregate analytics are implemented in the database layer. A dedicated analytics interface remains pending.
- **Ear-training audio:** a sample-based piano player is implemented with SFZ key/velocity mapping, four velocity layers, stereo WAV decoding, and bounded sample caching. Other sampled instruments and user-selectable timbres are not yet implemented.
- **Tuning scope:** the tuner is chromatic. It does not currently provide automatic string-by-string tuning plans or alternate-tuning workflows.
- **Progression streak:** the stored streak counts consecutive correct answers, not calendar days. The Analytics screen's current “days” label is inaccurate.
- **Badge progression:** 40 badge definitions are present, but unlock evaluation currently checks only a subset of badge IDs and conditions.
- **Audio-device selection:** the preferred device list is Windows-specific. Generic input enumeration and selection on Linux and macOS still need work.
- **Platform packages:** the current automated beta workflow publishes Windows x64 packages only. Linux/macOS packages and Android/iOS apps are not currently part of the release pipeline.

These limitations should be considered when interpreting exercise results and analytics.

## Development Practices

- Keep real-time audio capture callbacks short; perform analysis in the background worker.
- Keep DSP algorithms in `src/dsp/` and avoid coupling them to Flet controls.
- Keep music-theory definitions and calculations in `src/domain/`.
- Keep shared application state and notifications in `src/core/app_state.py`.
- Keep database access and local data paths in `src/storage/`.
- Keep screen-specific presentation in `src/ui/views/` and reusable UI elements in `src/ui/components/`.
- Add or update tests when changing behavior.
- Do not commit virtual environments, local databases, caches, or generated build output.

## Manual Audio Diagnostics

The repository includes two root-level utilities:

- `record_guitar_test.py` — records an input stream for manual inspection.
- `analyze_guitar_test.py` — analyzes recorded guitar audio and reports pitch-detection results.

Use these scripts when investigating input-level, device, or pitch-tracking behavior.

## License

No license has been added to the repository yet. Until a license is selected and committed, all rights remain with the copyright holder. Do not assume the repository is open source or that redistribution rights are granted beyond the terms explicitly stated by the copyright holder.
