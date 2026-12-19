# Bragi

**Train your ear. Understand every chord. Build a stronger fretboard.**

Bragi is a desktop music-practice and ear-training application for guitarists and other fretted-string players. It combines live instrument input, chromatic tuning, pitch and chord analysis, guided Trainer exercises, a structured Ear Training curriculum, contextual music-theory explanations, player profiles, and practice analytics.

Bragi is built with Python and Flet. Live audio capture and playback use SoundDevice/PortAudio, while NumPy supports the digital signal-processing pipeline. Player data, practice history, settings, and progression are stored locally in SQLite.

> **Project status: Bragi 1.0.0 — released.** The first production release is published, with downloadable packages for Windows x64, Linux x64, and macOS (universal DMG). The release workflow validates the project version, runs the automated test suite, builds each platform package, and attaches the resulting files to the official GitHub Release. Download the current release from the [Bragi Releases page](https://github.com/RunicAudio/Bragi/releases).

## Contents

- [Application Overview](#application-overview)
- [Features](#features)
  - [Home and Navigation](#home-and-navigation)
  - [Live Instrument Trainer](#live-instrument-trainer)
  - [Training Settings](#training-settings)
  - [Hint and Music Theory](#hint-and-music-theory)
  - [Chromatic Tuner](#chromatic-tuner)
  - [Ear Training](#ear-training)
  - [Analytics and Gamification](#analytics-and-gamification)
  - [Players and Instrument Configuration](#players-and-instrument-configuration)
  - [Motivational Footer](#motivational-footer)
- [Supported Instruments](#supported-instruments)
- [Audio and Signal Processing](#audio-and-signal-processing)
- [Current Scope and Limitations](#current-scope-and-limitations)
- [Installation and Releases](#installation-and-releases)
- [Development Setup](#development-setup)
- [Technology](#technology)
- [Project Structure](#project-structure)

## Project Use

Bragi is shared publicly so students can help test it. It is proprietary software, not open-source software. Public access to this repository is for testing only. Copying, modifying, selling, redistributing, or using Bragi for other purposes requires written permission from Arthur Bélanger, the creator and owner. All rights reserved.

## Application Overview

Bragi is organized around five primary views:

| View | Purpose |
|---|---|
| **Home** | Central navigation to the main practice tools |
| **Trainer** | Play generated note, chord, arpeggio, and scale targets using a connected instrument |
| **Tuner** | Monitor live pitch and tune individual strings |
| **Ear Training** | Develop pitch, interval, and chord recognition through generated listening exercises |
| **Analytics** | Review practice performance, progress, achievements, and areas for improvement |

The application uses a dark visual theme, Bragi branding, dedicated view backgrounds, persistent navigation, and player-specific practice data.

## Features

### Home and Navigation

- Central Bragi home hub with navigation to Trainer, Tuner, Ear Training, and Analytics.
- Persistent navigation between the five primary views.
- Player selection and access to instrument and audio-device settings.
- Dedicated visual backgrounds for the main views.

### Live Instrument Trainer

The Trainer generates musical targets and evaluates live input from the selected audio device. It supports four practice modes:

#### Single Note Recognition

- Generates a note and string target using the active instrument configuration.
- Displays the target note and string information.
- Tracks live pitch and checks the detected note against the target.
- Uses a configurable pitch tolerance and hold duration before accepting a match.

#### Strummed Chords

- Generates a chord target.
- Analyzes incoming audio with an FFT-based chromagram to estimate active pitch classes.
- Compares detected pitch classes with the target chord's pitch-class set.

#### Arpeggiated Chords

- Generates a chord target to be played one note at a time.
- Accumulates detected pitch classes over a rolling 2.5-second window.
- Evaluates the accumulated notes against the target chord.

#### Scale Recognition

- Generates a one-octave scale target.
- Guides the player through the scale one note at a time.
- Supports major, natural minor, major pentatonic, and minor pentatonic scale material.
- Records the completed scale exercise as a practice attempt.

Additional Trainer functions:

- Live note and pitch feedback.
- Automatic target evaluation and progression.
- Skip Target control.
- XP and consecutive-correct-answer streak display.
- Instrument-aware string numbering and tuning.
- Contextual Hint & Theory access.
- Practice attempts and results saved to the active player profile.

### Training Settings

The **Change Training Mode** button opens a consolidated Training Settings dialog. It contains:

- Practice mode selection: Single Note, Strummed Chord, Arpeggio Chord, or Scale Recognition.
- Auto-Advance Timing control.
- Adjustable hold duration from 0.2 to 3.0 seconds.

The Trainer advances after the target has met the relevant recognition conditions for the configured duration.

### Hint and Music Theory

The contextual **Hint & Theory** dialog adapts to the current Trainer target.

For single-note targets it can explain:

- Note name, MIDI number, and pitch class.
- Enharmonic spelling.
- The current string and fret location, plus other available fretboard positions.
- Interval relationship to C.
- Practical musical application and suggested practice.

For scale targets it can explain:

- Scale formula and scale degrees.
- Correctly spelled notes in the scale.
- The characteristic sound and practical musical uses.
- The relationship of the current target note to the scale.

For chord targets it provides progressive guidance:

- **Guide Me** reveals clues progressively.
- **Show Me the Answer** reveals the full chord explanation.
- Chord root and quality.
- Chord formula and correctly spelled chord tones.
- Interval names and semitone distances.
- Inversion and bass-note explanations.
- Arpeggio sequence guidance and practical voice-leading suggestions.

The theory system distinguishes diatonic spelling from chromatic semitone distance and supports enharmonic note spellings.

### Chromatic Tuner

The Tuner provides a live chromatic tuning display:

- Detected note name.
- Estimated frequency in hertz.
- Cents deviation from the nearest equal-tempered pitch.
- Animated visual tuning indicator.
- In-tune status feedback.
- Smoothed pitch display to reduce visual jitter.

The Tuner and Single Note Trainer use the shared live pitch state from the audio engine.

### Ear Training

Bragi includes a session-based Ear Training curriculum with four levels. Questions are generated independently of live instrument input and played through Bragi's built-in procedural Rhodes-style electric-piano synthesizer.

#### Level 1 — Foundations

Introduces basic listening and recognition skills:

- **Single Pitch:** identify the pitch class of a played note.
- **Melodic Intervals:** identify basic intervals played sequentially, ascending or descending.
- **Chord Quality:** distinguish foundational triad qualities.

The introductory Single Pitch and Melodic Intervals exercises begin with four answer choices. After 25 completed questions in an exercise, the full answer set becomes available.

#### Level 2 — Intermediate

Expands note, interval, and chord recognition:

- **Note Identification:** identify a note, including its octave.
- **Melodic Intervals:** identify the supported intervals within an octave.
- **Harmonic Intervals:** identify two notes played simultaneously.
- **Chord Quality:** distinguish a wider range of chord qualities.

Supported chord qualities include major, minor, diminished, suspended second, suspended fourth, dominant seventh, major seventh, and minor seventh.

#### Level 3 — Advanced

Introduces more complex intervals, chord structures, and voicings:

- **Interval Identification:** identify an interval in context, including starting-note recognition.
- **Compound Intervals:** recognize intervals extending beyond one octave.
- **Chord Identification:** identify a chord's root and quality across close, open, and spread voicings.
- **Chord Inversions:** recognize root position, first inversion, and second inversion for major, minor, and diminished triads.

The advanced exercises use an expanded register, approximately C2–C7 (MIDI 36–96).

#### Level 4 — Active Recall

Active Recall removes multiple-choice assistance and requires typed responses:

- **Note Recall:** enter the exact note name, including octave.
- **Interval Recall:** enter the starting note and interval name.
- **Chord Recall:** enter the chord root and quality.
- **Inversion Recall:** enter the chord quality and inversion.
- **Compound Interval Recall:** enter the complete compound interval name.

A built-in answer guide explains the expected response format. Typed answers are checked against the generated question, including supported musical terminology and aliases.

#### Playback, Sessions, and Progression

- Questions automatically play shortly after the Ear Training view opens or a new question is generated.
- The response timer starts after the question audio has finished playing.
- Users can manually replay the current question.
- Automatic playback does not count as a manual replay.
- The Next Question control can be used whether or not the current question has been answered.
- Correct/incorrect feedback, response time, and replay count are tracked.
- Question generation and playback callbacks are managed per question to prevent stale playback from affecting a newer question.
- Progress and attempt history are stored independently for each player.

Progression milestones use 20 attempts and a minimum of 16 correct answers (80%) to qualify for the next level. All four levels are currently selectable so the complete curriculum can be used without first completing the unlock milestones; progress and milestone tracking remain recorded.

#### Built-in Rhodes-Style Playback

Ear Training uses a lightweight procedural electric-piano model rather than a large external sample library. The model includes:

- Register-aware partials and slight inharmonicity.
- Independent partial decay.
- A short hammer transient.
- Velocity-dependent amplitude and brightness.
- A dry, centered output intended to keep notes, intervals, and chord qualities distinguishable.

The MIDI note-generation system covers the standard 88-key piano range, A0 (MIDI 21) through C8 (MIDI 108).

### Analytics and Gamification

Analytics combines Trainer and Ear Training records for the active player.

Available performance information includes:

- Total practice attempts and correct answers.
- Overall accuracy.
- Average response time.
- Trainer performance by exercise mode.
- Ear Training performance by exercise and curriculum level.
- Interval and chord-related performance breakdowns.
- Ear Training weak-area summaries.
- Average question replay frequency.
- XP, player level, and consecutive-correct-answer streak.
- Unlocked badges and Hero Boss challenge progress.

#### XP, Streaks, Badges, and Hero Boss

- Correct practice results award XP according to the gamification rules, with response-time and streak bonuses.
- Player levels are calculated from accumulated XP.
- The streak counts consecutive correct answers; it is not a calendar-based daily practice streak.
- Badge definitions cover Trainer, Tuner, Ear Training, and Analytics milestones. Only badges with implemented unlock conditions can currently be earned; some catalog entries are placeholders.
- The Hero Boss challenge tracks consecutive successful note, chord, and arpeggio targets completed within its response-time requirement.

### Players and Instrument Configuration

Bragi supports multiple named player profiles on the same installation. Profiles maintain separate:

- XP and level.
- Consecutive-correct-answer streak.
- Trainer practice history and analytics.
- Ear Training progress and attempt history.
- Badge unlocks and Hero Boss progress.
- Instrument and tuning configuration.

The Players dialog supports creating, switching, renaming, resetting, and deleting profiles. Resetting clears the selected player's progress while retaining the profile and its instrument configuration. The final remaining player cannot be deleted.

#### Supported Instruments

The instrument configuration system includes standard tunings for:

- Guitar.
- Bass.
- Ukulele.
- Baritone ukulele.
- Banjo.

Players can configure custom string counts and individual string note/octave assignments within the supported 1–12 string range. Configurations are saved per player and used by the Trainer when generating string targets.

### Motivational Footer

A compact footer appears throughout the application. It rotates Bragi encouragement and selected musician quotations when the active view changes.

## Supported Instruments

| Instrument | Standard tuning configuration |
|---|---|
| Guitar | Standard six-string guitar |
| Bass | Standard four-string bass |
| Ukulele | Standard high-G ukulele |
| Baritone ukulele | Standard baritone ukulele |
| Banjo | Standard five-string banjo |

Custom configurations can change string count and individual string pitches. The Trainer uses the active configuration when selecting and displaying string targets.

## Audio and Signal Processing

Bragi separates audio capture, analysis, and UI updates into dedicated components.

- **SoundDevice / PortAudio:** live input stream and audio-device access.
- **Pitch tracking:** autocorrelation, local peak selection, and parabolic interpolation to estimate fundamental frequency.
- **Chromagram analysis:** FFT-derived pitch-class energy for strummed chord recognition.
- **Arpeggio analysis:** rolling pitch-class history for notes played sequentially.
- **Tuner smoothing:** stabilizes displayed pitch and cents values.
- **Ear Training synthesis:** procedural Rhodes-style sound generation and playback.

The live pitch tracker currently analyzes a monophonic fundamental. Chord recognition uses a separate pitch-class analysis path.

## Current Scope and Limitations

Bragi is a practice and learning tool, not a full transcription or automatic guitar-tab system.

Current limitations include:

- It does not infer a complete guitar fingering, exact chord voicing, or string-by-string chord shape from a recording.
- Strummed-chord recognition compares pitch classes; it does not identify the exact inversion or note order.
- Arpeggio recognition checks accumulated chord tones; it does not validate the exact picking sequence or rhythm.
- Scale Recognition guides note-by-note pitch matching; it is not a general polyphonic scale-transcription system.
- The live pitch tracker is monophonic. Chord analysis is handled separately by the chromagram.
- The audio-device selection and preferred-device discovery have primarily been developed and tested in a Windows environment. Linux and macOS packaging are configured, but complete end-user audio-device compatibility still needs validation on those operating systems.
- Android and iOS packages are not currently configured as release targets.

These boundaries describe the current implementation and are not claims about planned features.

## Installation and Releases

### Download Bragi

**Use the official GitHub Releases page for every platform:**

**[Download Bragi — Windows, macOS, and Linux](https://github.com/RunicAudio/Bragi/releases)**

Open the latest release and download the package matching your operating system. Bragi 1.0.0 is currently available for Windows, macOS, and Linux from this page. Do not download the repository's source-code ZIP files as a substitute for an installer.

Expected release asset names:

| Platform | Release download |
|---|---|
| Windows 10/11, x64 | `Bragi-1.0.0-setup.exe` |
| macOS, universal | `Bragi-1.0.0-macOS-universal.dmg` |
| Linux, x64 | `Bragi-1.0.0-Linux-x64.tar.gz` |

These are the published Bragi 1.0.0 release assets. Future releases follow the same naming pattern with the updated version number. Download only files attached to an official Bragi release.

### Windows installation

1. Open the [Bragi Releases page](https://github.com/RunicAudio/Bragi/releases).
2. Under the latest release, download `Bragi-<version>-setup.exe`.
3. Double-click the downloaded installer.
4. Follow the Inno Setup installation prompts.
5. Launch **Bragi** from the Start menu or the desktop shortcut, if selected during installation.

If Windows SmartScreen displays a warning, verify that the installer came from the official Bragi Releases page. If you choose to proceed, select **More info**, then **Run anyway**.

The Windows installer includes the application, shortcuts, and an uninstaller.

### macOS installation

1. Open the [Bragi Releases page](https://github.com/RunicAudio/Bragi/releases).
2. Download `Bragi-<version>-macOS-universal.dmg`.
3. Open the downloaded disk image.
4. Drag **Bragi.app** into the **Applications** folder shown in the disk-image window.
5. Eject the Bragi disk image, then launch Bragi from Applications.

**macOS security notice:** The current DMG build is not signed and notarized with an Apple Developer ID. macOS may display a security warning or prevent the first launch. Only proceed if you downloaded the DMG from the official Bragi Releases page and are comfortable overriding that warning. Depending on your macOS version, you may need to Control-click **Bragi.app**, choose **Open**, and confirm **Open** again. The exact security prompt can vary by macOS version.

The release workflow creates a universal macOS disk image, but the complete application and audio-device workflow still needs validation on supported Mac hardware.

### Linux installation

1. Open the [Bragi Releases page](https://github.com/RunicAudio/Bragi/releases).
2. Download `Bragi-<version>-Linux-x64.tar.gz`.
3. Extract the archive using your desktop archive utility, or use a terminal:

   ```bash
   mkdir -p ~/Applications/Bragi
   tar -xzf ~/Downloads/Bragi-<version>-Linux-x64.tar.gz -C ~/Applications/Bragi
   ```

4. Open the extracted folder and locate the Bragi application executable.
5. If necessary, make the executable runnable:

   ```bash
   chmod +x ./<Bragi-executable>
   ```

6. Launch it from the file manager or terminal:

   ```bash
   ./<Bragi-executable>
   ```

Replace `<version>` with the release version and `<Bragi-executable>` with the executable present in the extracted package.

Bragi uses PortAudio for live audio input. On Debian/Ubuntu-based distributions, install the PortAudio runtime if it is not already present:

```bash
sudo apt update
sudo apt install libportaudio2
```

A working audio backend and permission to access the microphone/input device are also required for live Trainer and Tuner features. Ear Training uses Bragi's built-in synthesizer and does not require a connected instrument.

### Release process

The project version is maintained in `pyproject.toml`. A version tag beginning with `v` triggers the release workflow. The workflow:

1. Checks that the tag version matches `project.version`.
2. Installs dependencies and runs the complete automated test suite.
3. Builds the Windows application and Inno Setup installer.
4. Builds the Linux x64 archive.
5. Builds the macOS universal application and creates a DMG.
6. Publishes all three packages as assets on the GitHub Release if every required job succeeds.

Check [GitHub Actions](https://github.com/RunicAudio/Bragi/actions) for build status and the [GitHub Releases page](https://github.com/RunicAudio/Bragi/releases) for official downloads. A failed or incomplete workflow does not produce a complete public release.

## Development Setup

### Requirements

- Python 3.10 or newer.
- Git.
- A working audio input device for live Trainer and Tuner use.
- PortAudio and a compatible audio backend for the host operating system.
- Flet 1.1.4, as pinned by the project.

### Set up a development environment

Clone the repository and enter the project directory:

```bash
git clone https://github.com/RunicAudio/Bragi.git
cd Bragi
```

Create and activate a virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS shell:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project and test dependency:

```bash
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install pytest
```

Run the automated test suite:

```bash
python -m pytest -q
```

Run Bragi from source:

```bash
python -m flet run src/main.py
```

A connected audio input device is required to use live pitch tracking, Trainer, and Tuner features. Ear Training uses the built-in synthesizer and does not require a guitar input.

## Technology

| Technology | Role |
|---|---|
| Python 3.10+ | Application language and runtime |
| Flet 1.1.4 | Desktop UI and event handling |
| NumPy | Audio buffers and numerical processing |
| SoundDevice / PortAudio | Audio capture and playback |
| Pydantic | Typed data models and validation |
| SQLite | Local profiles, settings, practice history, and progression |
| pytest | Automated test suite |
| setuptools | Python packaging configuration |
| GitHub Actions | Automated testing and release builds |
| Flet Build Action | Hosted Windows, Linux, and macOS application builds |
| Inno Setup | Windows installer generation |

## Project Structure

```text
Bragi/
├── .github/
│   └── workflows/
│       ├── build.yml
│       └── tests.yml
├── installer.iss
├── pyproject.toml
├── src/
│   ├── assets/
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
│   │   ├── pitch_tolerance.py
│   │   ├── scale_definitions.py
│   │   └── tuner_smoothing.py
│   ├── dsp/
│   │   ├── audio_engine.py
│   │   ├── chromagram.py
│   │   ├── pitch_tracker.py
│   │   ├── rhodes_synth.py
│   │   └── sample_player.py
│   ├── storage/
│   │   ├── db_manager.py
│   │   └── path_utils.py
│   └── ui/
│       ├── app_shell.py
│       ├── components/
│       │   ├── header_nav.py
│       │   ├── motivational_footer.py
│       │   └── modals/
│       └── views/
│           ├── home_view.py
│           ├── trainer_view.py
│           ├── tuner_view.py
│           ├── ear_training_view.py
│           └── analytics_view.py
└── tests/
```

## License

No open-source license has been added to this repository yet. Unless and until a license is included, all rights remain reserved by the copyright holder.
