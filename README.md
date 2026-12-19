# Bragi

**Fretboard training, pitch accuracy, and ear development in one application.**

Bragi is a desktop music-practice application I built to help musicians develop the skills behind confident playing: knowing the fretboard, hearing and recognizing musical relationships, playing in tune, and understanding how notes, intervals, scales, and chords fit together.

It brings several practice tools into one place:

- A live Trainer for practicing notes, chords, arpeggios, and scales.
- A chromatic Tuner for checking the pitch of an instrument.
- A structured Ear Training program for recognizing notes, intervals, and chords by listening.
- Music-theory explanations connected to the exercises.
- Player profiles, practice records, achievements, and performance analytics.

Bragi is designed primarily for guitar and other fretted-string instruments. Its ear-training and theory tools can also be useful to musicians who play other instruments.

I wanted Bragi to be more than a tuner or a collection of unrelated exercises. The different sections are intended to support one another: practice finding notes on your instrument, learn how those notes form musical structures, train your ear to recognize those structures, and use your results to identify what needs more work.

Bragi is developed in Python using Flet. Its audio system uses SoundDevice and PortAudio to communicate with audio devices. NumPy supports the audio analysis, and SQLite stores application settings and player progress locally.

**Current project version: 1.0.1**

### What's New in v1.0.1

- **Generic audio input support:** Bragi detects supported microphones, audio interfaces, and other input devices across available audio backends.
- **Expanded ASIO compatibility:** Compatible ASIO devices on Windows can be selected alongside other supported inputs.
- **Flexible input routing:** Choose any available mono input or a pair of distinct inputs for stereo operation.
- **Per-device preferences:** Bragi remembers ASIO channel routing separately for each interface.
- **Default input selection:** Bragi starts with the operating system's default input until you select another detected device.
- **Clearer audio configuration:** The Audio Input and Config controls have descriptive labels, making key settings easier to identify.

- [Download Bragi from GitHub Releases](https://github.com/RunicAudio/Bragi/releases)
- [Report a problem or request a feature](https://github.com/RunicAudio/Bragi/issues)
- [View the source repository](https://github.com/RunicAudio/Bragi)

---

## Contents

- [Getting Started](#getting-started)
- [Understanding the Main Views](#understanding-the-main-views)
  - [Home](#home)
  - [Trainer](#trainer)
  - [Tuner](#tuner)
  - [Ear Training](#ear-training)
  - [Analytics](#analytics)
- [Players and Instruments](#players-and-instruments)
- [Audio Setup](#audio-setup)
- [How Bragi Works](#how-bragi-works)
- [Technology](#technology)
- [Installation](#installation)
- [Development and Testing](#development-and-testing)
- [Project Structure](#project-structure)
- [Current Limitations](#current-limitations)
- [Project Use and License](#project-use-and-license)

---

## Getting Started

### First launch

When you first open Bragi:

1. Select or create a player profile.
2. Open the audio-device settings and choose the input connected to your instrument.
3. Select the instrument and check its tuning.
4. Open the Trainer to work on notes, chords, arpeggios, or scales.
5. Use Ear Training separately to practice recognizing sounds without relying on your instrument.
6. Check Analytics periodically to see how your accuracy and consistency are developing.

You do not need an instrument connected to use Ear Training. The questions are generated and played by Bragi itself. A working audio input is required for the live Trainer and Tuner.

### A practical way to use Bragi

A useful practice session could look like this:

1. **Tune first.** Use the Tuner to make sure your instrument is in tune.
2. **Work on the fretboard.** Use Single Note Recognition to locate notes accurately.
3. **Apply the notes musically.** Move to chord, arpeggio, or scale exercises.
4. **Train your ear.** Complete a short Ear Training session without looking at your instrument.
5. **Review your results.** Use Analytics to find areas that need more attention.

The goal is consistent, deliberate practice. Accuracy is more important than rushing through targets.

---

## Understanding the Main Views

Bragi has five main sections: Home, Trainer, Tuner, Ear Training, and Analytics.

### Home

Home is the central navigation screen. It provides access to the main practice sections and the application settings.

The header navigation includes clearly labeled utility buttons:

- **Config** (music-note icon) opens the instrument and string-tuning configuration. Choose your instrument, set the number of strings and frets, and select standard or custom tuning.
- **Audio Input** (microphone icon) opens the audio input settings. Choose the device connected to your instrument, configure ASIO input channels when using an ASIO interface, and test the incoming signal.

The icons remain in place, but the text labels make each control easier to identify.

Use the main header buttons to move between Trainer, Tuner, Ear Training, and Analytics, and use Players to switch or manage player profiles.

### Trainer

The Trainer listens to your instrument through the selected audio input. It generates a musical target and checks whether you play the correct note or notes.

There are four training modes.

#### 1. Single Note Recognition

Bragi gives you a note target and a string location based on your selected instrument and tuning.

Your job is to find and play that note. Bragi listens to the incoming signal, estimates its pitch, and checks it against the target.

The Trainer provides live note and pitch feedback. A target is accepted when the detected pitch is within the configured tolerance for the required hold duration. The current pitch tolerance is 12 cents in either direction.

This mode is useful for learning the notes across the fretboard rather than relying on memorized shapes or familiar positions.

#### 2. Strummed Chords

Bragi gives you a chord target to play. It analyzes the incoming sound and estimates which of the twelve musical pitch classes are present.

It then compares those detected pitch classes with the notes that make up the target chord.

This is intended for checking whether the chord tones are present. It does not determine the exact fingering or string-by-string voicing.

#### 3. Arpeggiated Chords

This mode gives you a chord target to play one note at a time.

Because the notes are not played simultaneously, Bragi keeps a short rolling history of detected pitch classes and compares the accumulated notes with the target chord.

This is useful for practicing chord tones individually and hearing how they relate to the full chord.

#### 4. Scale Recognition

Bragi generates a scale target and guides you through it one note at a time.

The current scale material includes:

- Major
- Natural minor
- Major pentatonic
- Minor pentatonic

Play each note as prompted. Bragi checks the pitch and records the completed exercise.

#### Trainer controls and feedback

Depending on the current mode, the Trainer includes:

- Live note and pitch feedback.
- Automatic target checking and progression.
- A control to skip the current target.
- Configurable hold duration and auto-advance behavior.
- XP and consecutive-correct-answer streak information.
- Instrument-aware string and tuning information.
- A contextual **Hint & Theory** section.
- Saved practice attempts for the active player.

#### Hint & Theory

Hint & Theory connects the exercise to the music behind it. The information changes depending on whether the current target is a note, scale, or chord.

For note targets, it can show note names, enharmonic spellings, MIDI and pitch-class information, fretboard positions, and interval relationships.

For scale targets, it explains the scale formula, scale degrees, note spelling, and the role of the current note.

For chord targets, it can explain the root, chord quality, chord formula, intervals, inversions, and chord tones. The **Guide Me** option reveals information progressively, while **Show Me the Answer** displays the full explanation.

Use these explanations to understand why a target is correct, not simply to get through the exercise.

### Tuner

The Tuner listens to your selected audio input and displays the nearest detected note.

It shows:

- The detected note name.
- The estimated frequency in hertz.
- How far the pitch is above or below the nearest equal-tempered note, measured in cents.
- A visual tuning indicator and in-tune feedback.

The displayed pitch is smoothed to make the indicator easier to read and reduce rapid visual movement.

The Tuner is chromatic, so it can display the notes between the strings' standard tuning pitches as well. It does not require you to use a particular tuning.

For the clearest reading, play one string at a time and let the note ring without other strings sounding.

### Ear Training

Ear Training is separate from the live instrument input. Bragi generates musical examples and plays them through its built-in Rhodes-style electric-piano synthesizer.

The purpose is to develop recognition by listening. Try to identify the sound before looking at the answer or using an instrument to check it.

There are four curriculum levels.

#### Level 1 — Foundations

Introduces the basic listening skills:

- **Single Pitch:** recognize the pitch class of a note.
- **Melodic Intervals:** recognize basic intervals played one after another, ascending or descending.
- **Chord Quality:** distinguish foundational triad qualities.

Some introductory exercises begin with four answer choices. The available answer set expands after 25 completed questions in the relevant exercise.

#### Level 2 — Intermediate

Builds on the fundamentals:

- **Note Identification:** identify a note, including its octave.
- **Melodic Intervals:** recognize supported intervals within an octave.
- **Harmonic Intervals:** recognize two notes played at the same time.
- **Chord Quality:** distinguish a wider range of chord types.

Supported chord qualities include major, minor, diminished, suspended second, suspended fourth, dominant seventh, major seventh, and minor seventh.

#### Level 3 — Advanced

Introduces more complex listening and chord structures:

- **Interval Identification:** identify intervals in context.
- **Compound Intervals:** recognize intervals larger than an octave.
- **Chord Identification:** identify a chord's root and quality across different voicings.
- **Chord Inversions:** recognize root position, first inversion, and second inversion for supported triads.

#### Level 4 — Active Recall

Active Recall removes the multiple-choice options. You must type the answer yourself.

Depending on the exercise, you may need to enter:

- A note name and octave.
- A starting note and interval.
- A chord root and quality.
- A chord quality and inversion.
- A compound interval name.

The answer guide explains the expected format. Bragi checks the response against the generated question and accepts supported musical terminology and aliases.

#### Playback and session behavior

- Questions play automatically when a question is generated.
- The response timer begins after the audio has finished playing.
- You can replay the current question manually.
- Automatic playback is not counted as a manual replay.
- You can move to the next question without answering the current one.
- Bragi records correctness, response time, and manual replay count.

#### Progression

The curriculum records progress toward level milestones. The milestone standard is 20 attempts with at least 16 correct answers (80%).

At present, all four levels can be selected without completing the unlock milestones first. This allows the full curriculum to be tested and used while progress is still tracked.

#### The built-in piano sound

Ear Training uses a lightweight procedural Rhodes-style electric-piano synthesizer. It does not depend on a large external piano sample library.

The sound is generated in real time using a combination of partials, note decay, a short hammer-like attack, and velocity-dependent changes in volume and brightness. The intention is to provide a clear, consistent sound for comparing notes, intervals, and chords without requiring a large collection of audio files.

The note generator covers the standard 88-key piano range, from A0 to C8.

### Analytics

Analytics gives you a record of how your practice is going. It uses the saved Trainer and Ear Training results for the currently selected player.

Depending on the activity, it can show:

- Total attempts and correct answers.
- Overall accuracy.
- Average response time.
- Trainer results by exercise mode.
- Ear Training results by level and exercise.
- Performance on individual notes, intervals, and chords.
- Areas where your Ear Training results are weaker.
- Average manual replay frequency.
- XP, player level, and consecutive-correct-answer streak.
- Earned badges and Hero Boss progress.

Use Analytics to look for patterns. For example, if your note exercises are accurate but your chord exercises are not, spend more time identifying chord tones and hearing the relationship between them.

#### XP, streaks, badges, and Hero Boss

Bragi includes a basic progression system to make practice history visible.

- Correct results award XP according to the application's scoring rules.
- Accumulated XP determines the player's level.
- The streak counts consecutive correct answers; it is not a daily calendar streak.
- Badges are awarded when their implemented conditions are met.
- Hero Boss tracks consecutive successful note, chord, and arpeggio targets against its challenge requirements.

The badge area may contain entries whose unlock conditions are not yet implemented. Those entries cannot currently be earned.

---

## Players and Instruments

### Player profiles

Bragi supports multiple player profiles on one installation. Each profile keeps its own practice information, including:

- XP and player level.
- Correct-answer streak.
- Trainer attempts and results.
- Ear Training progress and attempts.
- Earned badges.
- Hero Boss progress.
- Instrument and tuning configuration.

The Players dialog lets you create, select, rename, reset, and delete profiles.

Resetting a profile clears that player's practice progress but keeps the profile and its instrument configuration. The final remaining player cannot be deleted.

### Supported instruments

Bragi includes standard tuning configurations for:

| Instrument | Included standard configuration |
|---|---|
| Guitar | Six-string standard guitar |
| Bass | Four-string standard bass |
| Ukulele | Standard high-G ukulele |
| Baritone ukulele | Standard baritone ukulele |
| Banjo | Standard five-string banjo |

You can also configure a custom instrument with between 1 and 12 strings and assign the note and octave for each string.

The active configuration affects how the Trainer chooses and displays string targets. Check the tuning before starting an exercise, especially if you use an alternate tuning.

---

## Audio Setup

The Trainer and Tuner need an audio input that receives your instrument signal. This can be an audio interface, a USB instrument device, or another supported input.

### Choosing an input

1. Connect and turn on your audio device before opening Bragi.
2. Open the audio input settings.
3. Select the input that receives your instrument.
4. Confirm the device's input level is working.
5. Return to the Trainer or Tuner and test a note.

Bragi initially selects the operating system's default input device and keeps it at the top of the list. Every detected input endpoint is available in the standard **Audio Input** list; no manufacturer, interface model, or Windows audio backend is required or assumed. Your selection is saved and restored while that endpoint remains available.

When the same physical interface is exposed through more than one host API, Bragi keeps those backend choices separate. This lets you choose, for example, either the Windows shared-mode endpoint or that interface's ASIO endpoint rather than silently substituting one for the other. The operating-system default always remains first. On Windows, ASIO endpoints are listed immediately after the system default as a preference, but they never replace or hide it or any other detected input.

**Show advanced devices** exposes additional raw driver endpoints, including duplicate labels that are normally collapsed within the same host API. This is useful for troubleshooting or when a driver exposes multiple similarly named endpoints.

Bragi uses PortAudio's device and host-API enumeration rather than a manufacturer-specific device list. On macOS this normally means Core Audio devices. On Linux, the available choices depend on the PortAudio build and installed audio stack; commonly exposed host APIs include ALSA, JACK, and PulseAudio. PipeWire systems may expose inputs through compatible ALSA or PulseAudio interfaces, depending on the system configuration.

### ASIO audio interfaces

ASIO is a Windows-specific PortAudio backend. Bragi can list and use any compatible input endpoint exposed by an installed ASIO driver; it does not assume a particular manufacturer, interface model, or channel layout.

When an ASIO device is selected, use **ASIO input channels** to choose the signal Bragi receives:

- **Mono:** select any individual input reported by the driver.
- **Stereo:** select any two distinct inputs reported by the driver.

The available choices are generated from the selected device's reported input-channel count. By default, Bragi selects the first available stereo pair, or the only available mono input. You can change the routing, and Bragi remembers the selection separately for each ASIO device.

ASIO support described here is Windows-specific. The device must provide a working ASIO driver; Bragi cannot expose ASIO for hardware whose manufacturer does not provide one.

### Getting a clean signal

For reliable pitch detection:

- Avoid clipping the input.
- Keep the instrument signal clearly above the noise floor.
- Play one note cleanly when using the Tuner or Single Note Recognition.
- Mute strings that are not part of the exercise.
- Avoid excessive distortion or modulation when checking pitch.
- If a note is not detected consistently, check the selected input and input level before changing your playing technique.

The live pitch tracker is designed for monophonic input. Chord exercises use a separate analysis method.

### Developer diagnostics

Bragi includes an optional Developer Diagnostics setting in the audio setup area. It enables more detailed terminal logging for troubleshooting.

Normal operation uses concise logging. Enable developer diagnostics when you are investigating an audio-device or stream problem and need additional technical information.

---

## How Bragi Works

You do not need to understand the audio code to use Bragi, but it helps to know what the application is listening for.

### 1. Live audio capture

When you use the Trainer or Tuner, Bragi opens an input stream through SoundDevice and PortAudio.

The audio engine receives the signal from the selected device and passes audio data to the analysis components. Audio capture and analysis are handled separately from the visual interface so that the application can continue updating while audio is being processed.

### 2. Pitch tracking for single notes

The pitch tracker estimates the fundamental frequency of a note.

In simple terms, it looks for the repeating pattern in the incoming waveform and estimates how quickly that pattern repeats. That frequency is then translated into a musical note and a cents difference from the nearest equal-tempered pitch.

This is the information used by the Tuner and Single Note Recognition.

A single-note pitch tracker is not the same thing as a polyphonic transcription system. When several notes sound together, their frequencies overlap and the fundamental can become harder to identify reliably.

### 3. Chromagram analysis for chords

For strummed chords, Bragi uses a different process.

It analyzes the frequency content of the audio and groups the energy into the twelve pitch classes used in Western equal-tempered music: C, C-sharp, D, and so on.

This representation is called a chromagram. It helps Bragi estimate which note classes are present without needing to identify the exact octave of every note.

The detected pitch classes are compared with the pitch classes expected in the target chord.

### 4. Arpeggio recognition

An arpeggio is played one note at a time, so all chord tones are not present in the signal at once.

Bragi keeps a short rolling history of detected pitch classes and compares the notes collected during that window with the target chord. This lets it evaluate an arpeggio without treating it like a simultaneous strummed chord.

### 5. Ear Training sound generation

Ear Training does not use the live input analysis path. It generates notes and musical examples internally and plays them through the built-in synthesizer.

That separation means you can use Ear Training without connecting a guitar or audio interface.

### 6. Saving practice information

Bragi uses a local SQLite database to store player profiles, settings, instrument configurations, practice attempts, and progression.

The data is organized by player, so switching profiles changes which practice history and progress are displayed. Your practice records are stored locally with the application rather than being part of an online account system.

---

## Technology

Bragi is built using the following core technologies:

| Technology | What it does in Bragi |
|---|---|
| **Python** | Main application language and application logic |
| **Flet** | Desktop user interface |
| **SoundDevice** | Audio input and playback interface for Python |
| **PortAudio** | Cross-platform audio I/O layer used by SoundDevice |
| **NumPy** | Numerical operations used in audio analysis and synthesis |
| **SQLite** | Local storage for profiles, settings, and practice history |
| **Pydantic** | Data validation and structured application models |
| **pytest** | Automated testing |

The project is organized into separate areas for the user interface, audio processing, music and exercise logic, and local storage. This separation makes it easier to test individual parts and maintain the application as it grows.

---

## Installation

### Download a release

The recommended way to use Bragi is to download a packaged release:

**[Open the official Bragi Releases page](https://github.com/RunicAudio/Bragi/releases)**

Choose the release asset for your operating system. Do not use the GitHub source-code ZIP as an installer.

### Windows

1. Download the Windows installer from the Releases page.
2. Run the installer.
3. Follow the installation prompts.
4. Launch Bragi from the Start menu or the desktop shortcut if you selected one.

If Windows displays a SmartScreen warning, first verify that the installer came from the official Bragi Releases page. Windows may show this warning for applications that do not have a reputation established through its signing and distribution systems.

### macOS

1. Download the macOS disk image from the Releases page.
2. Open the DMG.
3. Drag Bragi into the Applications folder.
4. Eject the disk image and open Bragi from Applications.

The macOS package may display a security warning if the application is not signed and notarized with an Apple Developer ID. Only proceed if you have verified that the file came from the official Bragi Releases page. The exact steps for opening an unsigned application depend on your macOS version.

### Linux

1. Download the Linux archive from the Releases page.
2. Extract the archive.
3. Run the Bragi executable from the extracted folder.

For Debian- or Ubuntu-based distributions, the PortAudio runtime may be required for live audio input:

```bash
sudo apt update
sudo apt install libportaudio2
```

Your Linux system must also have a working audio backend and grant Bragi access to the input device. Ear Training uses the built-in synthesizer and does not require a connected instrument.

Packaged builds and audio-device behavior can differ between operating systems. Windows is currently the primary environment for audio-device development and validation.

---

## Development and Testing

Bragi is developed in Python. The project requires Python 3.10 or newer.

### Clone the repository

```bash
git clone https://github.com/RunicAudio/Bragi.git
cd Bragi
```

### Create a virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install pytest
```

### Run the test suite

```bash
pytest -q
```

### Run the application from source

```bash
python -m flet run src/main.py
```

The exact launch command can depend on the installed Flet CLI version and development environment.

### Releases and automated builds

The project version is maintained in `pyproject.toml`. The GitHub Actions release workflow is triggered by version tags that begin with `v`.

The release process checks that the tag matches the project version, runs the automated tests, and builds the platform packages. The resulting artifacts are then attached to the GitHub Release.

The repository also contains automated test workflows. These are used to catch regressions before changes are included in a release.

---

## Project Structure

The main source code is separated by responsibility:

| Area | Responsibility |
|---|---|
| `src/ui/` | Application shell, screens, dialogs, and visual components |
| `src/dsp/` | Audio capture, pitch tracking, chromagram analysis, and sound generation |
| `src/domain/` | Instrument definitions, music concepts, and Ear Training logic |
| `src/storage/` | SQLite database access and persistence |
| `src/core/` | Shared application services and configuration |
| `tests/` | Automated tests for application behavior |

The exact contents of each folder may change as the project develops, but the general separation between interface, audio, domain logic, and storage is intentional.

---

## Current Limitations

Bragi is a practice and learning application. It is not intended to replace a full digital audio workstation, a professional transcription system, or a complete music-theory reference.

Some important boundaries of the current implementation:

- The live pitch tracker is designed primarily for one note at a time.
- Chord recognition estimates pitch classes; it does not identify exact string-by-string fingering or a complete guitar voicing.
- Strummed chord recognition does not determine the exact inversion or note order.
- Arpeggio recognition checks accumulated chord tones; it does not validate the exact picking sequence or rhythm.
- Scale Recognition checks notes one at a time; it is not a general polyphonic scale-transcription system.
- Audio-device names, driver behavior, and available input modes depend on the operating system and connected hardware.
- ASIO input and per-device channel routing are available on Windows for compatible interfaces with installed ASIO drivers.
- Windows is the primary environment for audio-device development and testing. macOS and Linux packages are provided, but audio compatibility should be validated on the individual system.
- Android and iOS are not current release targets.

These are descriptions of what the application currently does, not promises about future features.

---

## Project Use and License

Bragi is developed and maintained by Arthur Bélanger under RunicAudio.

The repository is publicly accessible so students and other invited testers can inspect the project, report problems, and help test releases. **Public repository access does not make Bragi open-source software.**

Unless written permission is provided by the creator and owner, you may not copy, modify, sell, redistribute, sublicense, or use Bragi or its source code for other purposes.

For permission requests, contact the project owner through the [RunicAudio GitHub profile](https://github.com/RunicAudio).

**Copyright © 2026 Arthur Bélanger. All rights reserved.**
