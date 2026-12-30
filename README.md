# Bragi

**Learn your fretboard, improve your pitch, and train your musical ear.**

Bragi is a desktop music-learning app for guitar, bass, ukulele, banjo, and piano-style keyboards. It brings together tools for learning notes across the fretboard and keyboard, checking your tuning, practising chords and scales, and recognizing musical sounds by ear.

Bragi includes:

- **Trainer** — practise notes, chords, arpeggios, and scales with your fretted instrument.
- **Vocal Trainer** — develop pitch accuracy and vocal control through guided singing exercises and performance assessment.
- **Study** — explore note names on a keyboard or configured fretboard.
- **Tuner** — check the tuning of any string.
- **Ear Training** — practise identifying notes, intervals, and chords by listening.
- **Hint & Theory** — understand notes, scales, chords, and arpeggios with musical explanations and visual fretboard maps.
- **Analytics** — review your practice results and progress.
- **Player profiles** — keep practice records separate for different players.

Trainer and Tuner currently focus on configured fretted-string instruments. Vocal Trainer uses a microphone or selected audio input to assess singing. Its Freshman exercise workspace is currently playable; higher-level curricula are visible, but their guided exercises are not yet available. Study supports keyboard and configured fretboard exploration. Direct keyboard MIDI input and keyboard-specific exercise tracking are planned for a later stage. Ear Training can be used without an instrument connected.

**Current version: 1.0.3**

## Previous Release Highlights (v1.0.2)

Since v1.0.0, Bragi has received improvements to audio setup, device compatibility, and the user interface.

- **More audio input choices:** select supported microphones, audio interfaces, and other input devices exposed by your computer.
- **General ASIO support on Windows:** use compatible ASIO audio interfaces without needing a specific brand or model.
- **Flexible ASIO channel selection:** choose one input for mono or two separate inputs for stereo.
- **Saved device settings:** Bragi remembers your ASIO channel selection for each interface.
- **Improved device selection:** the operating system's default input remains available, with options to view advanced devices when needed.
- **Clearer controls:** the instrument settings and audio settings are labelled **Config** and **Audio Input**.
- **Audio and packaging improvements:** improved audio-device handling and updated Windows, macOS, and Linux release packages.

## Download Bragi

Download the latest release for your operating system:

**[Bragi Releases](https://github.com/RunicAudio/Bragi/releases)**

- [Report a problem or request a feature](https://github.com/RunicAudio/Bragi/issues)
- [View the source repository](https://github.com/RunicAudio/Bragi)

---

## Getting Started

When you first open Bragi:

1. **Choose a player.** Select an existing profile or create one in the Players control.
2. **Set up your instrument.** Open **Config** and choose your instrument and tuning.
3. **Connect your instrument.** Open **Audio Input** and select the input your instrument is connected to.
4. **Check your tuning.** Open Tuner and play one string at a time.
5. **Study musical material.** Open Study, choose Keyboard or Fretboard, then explore notes, scales, chords, or arpeggios. Use Config to set the exact instrument configuration.
6. **Practise your voice.** Open Vocal Trainer, choose an available exercise, listen to its reference, then sing when recording begins.
7. **Start instrument or ear practice.** Open Trainer or Ear Training and choose an exercise.
8. **Review your progress.** Visit Analytics to see your results.

You need an audio input connected to your instrument to use Trainer and Tuner. Vocal Trainer also needs a working microphone or audio input, but does not require an instrument. **Ear Training does not require an instrument or microphone**; Bragi plays the questions for you.

### Need more help?

Open the **Help** dialog inside Bragi for a guide to the main screens and controls. It explains Trainer, Vocal Trainer, Study, Tuner, Ear Training, Analytics, player profiles, instrument settings, and audio setup.

Active Recall also has its own **Answer Guide**, which explains how to enter answers.

---

## Features

### Home

Home is the starting point for the main learning and practice tools. Use its six circular shortcuts or the navigation controls in the header to open Trainer, Study, Tuner, Ear Training, Vocal Trainer, or Analytics. The Bragi logo in the header returns you to Home.

The main settings are available in the header:

- **Players** — create or select a player profile.
- **Config** — choose an instrument and set its tuning.
- **Audio Input** — choose the microphone or audio-interface input Bragi should listen to.
- **Help** — open the in-app guide.

### Trainer

Trainer listens to your instrument and checks the notes you play. Select a mode with **Change Training Mode**.

**Single Note**

Bragi displays a note and a suggested string. Find and play that note on your instrument. The live display shows the note Bragi detects. The pitch must be within 12 cents of the target for the required hold time.

**Strummed Chord**

Bragi displays a chord. Strum the chord and let it ring. Bragi checks whether the notes belonging to the target chord are present in the sound. It does not check your exact fingering or string-by-string voicing.

**Arpeggio Chord**

Bragi displays a chord. Play its notes one at a time rather than strumming them together. Bragi checks the notes detected over a short period against the target chord.

Trainer chord challenges use eight supported qualities: Major, Minor, Dominant 7th, Major 7th, Minor 7th, Sus4, Sus2, and Diminished.

**Scale Recognition**

Bragi gives you a scale and guides you through it one note at a time. The available scale types include:

- Major
- Natural minor
- Major pentatonic
- Minor pentatonic

**Trainer controls and feedback**

- **Change Training Mode** selects the exercise.
- **Skip Target** moves to another target.
- **Hint & Theory** explains the current note, chord, or scale.
- **Guide Me** reveals hints progressively when available.
- **Show Me the Answer** displays the full explanation when available.
- Live pitch feedback shows what Bragi is hearing.
- XP and your correct-answer streak show your current practice progress.

Some controls and information depend on the selected training mode. Open the in-app Help dialog for more guidance.

#### Visual fretboard maps

Open **Hint & Theory** to see where the exercise notes are located on your selected instrument. The fretboard map uses the active instrument and tuning, so its string labels, open notes, and note positions match your configuration.

- **Single Note:** the map marks every visible position for the target pitch class, highlights the exact target note, and identifies the assigned string.
- **Scale Recognition:** the map highlights the notes that belong to the selected scale and marks the current target note.
- **Strummed Chord:** the map highlights the chord tones across the visible fretboard.
- **Arpeggio Chord:** the map highlights the same chord tones, helping you locate the notes before playing them one at a time.

The fretboard is drawn with proportional fret spacing and labels for the strings and frets. Note markers show the note name at each highlighted position. Scale and chord maps show all matching pitch-class positions in the displayed fret range, while the single-note map also distinguishes the exact target MIDI note from other occurrences of the same pitch class.

You can **zoom in and move around the fretboard** to inspect note positions more closely. This is useful when the fretboard is displayed on a smaller screen.

The fretboard also has decorative inlay markers that spell **BRAGI** across the first five marked frets. Each letter uses an Elder Futhark rune: B (Berkano), R (Raidho), A (Ansuz), G (Gebo), and I (Isa). Standard fretboard dots appear again at the later marked frets, including the double dots at fret 12. These inlays are decorative and do not represent notes or change with the exercise.

The Hint & Theory dialog also explains note names, scale formulas, chord construction, intervals, and practical musical uses. Chord and arpeggio exercises include **Guide Me** for progressive clues and **Show Me the Answer** for the complete explanation.

### Study

Study provides an interactive keyboard and fretboard workspace. Keyboard layouts include four common sizes:

- **37 keys:** C2–C5
- **61 keys:** C2–C7
- **73 keys:** E1–E7
- **88 keys:** A0–C8

Choose Keyboard or Fretboard in Study. Open Config to set the exact keyboard size or fretted-instrument configuration, including string count and tuning. Select Single Notes, Scales, Chords, or Arpeggios, then choose the root note and scale/chord type. Root notes and the remaining material tones are highlighted across the selected instrument. On the keyboard, select a key to set the root note. The keyboard scales to the available window width and can scroll horizontally when the full range does not fit. The fretboard uses the active instrument configuration and supports zooming and panning. Select **Practice in Trainer** to transfer the chosen material into the corresponding existing Trainer exercise.

Study currently provides visual exploration and a handoff to Trainer. Direct MIDI input and keyboard-specific practice tracking remain future work.

### Tuner

Tuner is a chromatic tuner. It listens to your selected audio input and shows the nearest note, its pitch, and how far it is from the correct pitch.

1. Open Tuner.
2. Play one open string at a time.
3. Check the note name and cents reading.
4. Adjust the tuning peg until the needle is near the centre and the display indicates **IN TUNE**.
5. Repeat for each string.

A negative cents reading means the note is flat. A positive reading means it is sharp. For a steady reading, let one note ring clearly and mute the other strings.

### Vocal Trainer

Vocal Trainer develops pitch accuracy, sustained-note control, and vocal flexibility. It uses the selected audio input to analyse your voice; connect a microphone or another suitable input before starting an exercise.

The curriculum is organized into four cumulative levels:

- **Freshman:** Pitch Matching, Sustained Notes, and Scale Singing.
- **Sophomore:** adds Interval Singing, Arpeggio Singing, and Pitch Slides.
- **Junior:** adds Chromatic Scales, Melodic Reproduction, and Vibrato Control.
- **Senior:** adds Register Transitions, Advanced Melodic Reproduction, Extended Arpeggios, and Expressive Pitch Control.

The Freshman exercise workspace is currently playable. The higher-level curricula and their requirements are displayed, but their guided exercise workspaces are not yet available.

**Completing a Freshman exercise**

1. Choose **Start** beside Pitch Matching, Sustained Notes, or Scale Singing.
2. Listen to the reference. Bragi begins microphone capture automatically when reference playback finishes.
3. Sing the requested pitch or pattern. Live feedback displays the detected note, cents deviation, confidence, and pitch stability.
4. Select **Finish Exercise** to stop capture and calculate the score, or **Cancel** to discard the current attempt. Cancelling retains previously saved scores.
5. Review the latest score, including pitch accuracy, duration coverage, stability, and voiced-frame count.

After completing all required Freshman exercises, select **Assess Freshman Level**. Advancement requires at least **80% overall** and completion of every required exercise. Progress and best exercise scores are saved per player. Advancement is based on demonstrated performance, not XP.

### Ear Training

Ear Training helps you recognize musical sounds without using your instrument. Bragi plays notes and musical examples through its built-in electric-piano sound.

There are four levels:

**1. Foundations**

- **Single Pitch** — identify the pitch class of a note.
- **Melodic Intervals** — identify the distance between notes played one after another.
- **Chord Quality** — recognize basic chord types.

**2. Intermediate**

- **Note Identification** — identify a note, including its octave.
- **Melodic Intervals** — identify intervals played in sequence.
- **Harmonic Intervals** — identify two notes played together.
- **Chord Quality** — recognize a wider range of chord types.
- **Chord Arpeggios** — recognize chord sounds played one note at a time.

**3. Advanced**

- **Interval Identification** — identify intervals and their starting notes.
- **Compound Intervals** — recognize intervals larger than an octave.
- **Chord Identification** — identify a chord's root and quality.
- **Chord Inversions** — identify the arrangement of supported chord inversions.

**4. Active Recall**

Active Recall removes the multiple-choice answers. Listen to the question and type your answer. The Answer Guide beside the answer area explains the required format.

**Using Ear Training**

- A question plays when it is presented.
- Use **Replay Audio** if you want to hear it again.
- Enter or select your answer, then submit it.
- Use **Next Question** when you are ready to continue.
- Bragi records your answers, response time, and manual replays.

All four levels are currently available. Progress is still recorded toward level milestones. The milestone standard is 20 attempts with at least 16 correct answers.

### Analytics

Analytics shows the practice results saved for the selected player. Use it to see what is going well and what could use more work.

Depending on your activity, Analytics can show:

- Number of attempts and correct answers.
- Overall accuracy and average response time.
- Results across Trainer modes.
- Ear Training results by level and exercise.
- Performance on individual notes, intervals, and chords.
- Areas that may need more practice.
- XP, player level, and correct-answer streak.
- Badges and Hero Level Challenge progress.

Your streak counts consecutive correct answers; it is not a daily streak. Some badge entries may be visible before their unlock conditions are available.

---

## Players and Instrument Setup

### Player profiles

Bragi supports multiple player profiles on one installation. Each profile has its own practice history and progress, including Trainer results, Ear Training results, Vocal Trainer exercise scores and level progression, XP, streaks, badges, and instrument settings.

Use **Players** to create, select, rename, reset, or delete a profile. Resetting a profile clears its practice progress while keeping the profile and its instrument configuration.

Select the correct profile before practising so your results are saved in the right place.

### Instruments and tuning

Bragi includes standard configurations for:

| Instrument       | Standard configuration                                |
| ---------------- | ----------------------------------------------------- |
| Keyboard         | 37, 61, 73, or 88 keys                                |
| Guitar           | Six-string standard tuning; configurable string count |
| Bass             | Four-string standard tuning                           |
| Ukulele          | Standard high-G tuning                                |
| Baritone ukulele | Standard baritone tuning                              |
| Banjo            | Standard five-string tuning                           |

To change your setup:

1. Open **Config**.
2. Choose **Keyboard** or **Fretboard**.
3. For a keyboard, select 37, 61, 73, or 88 keys.
4. For a fretboard, choose the instrument family and string count.
5. Select **Standard** or **Custom** tuning.
6. For a custom setup, enter the note and octave for each string.
7. Set the fret count if needed, then save the configuration.

Custom configurations support 1 to 12 strings. The selected instrument and tuning affect the string targets shown in Trainer and the notes used by the Tuner.

---

## Audio Setup

Trainer and Tuner need to receive your instrument's signal through a microphone or audio interface.

### Choose an audio input

1. Connect and turn on your microphone or audio interface.
2. Open **Audio Input**.
3. Select the input connected to your instrument.
4. Play a note and check that the signal indicator responds.
5. Return to Trainer or Tuner and test the input.

Bragi provides two kinds of selection:

- **System Default** uses the input currently selected by your operating system. Bragi resolves this route whenever it opens or restarts audio capture, so it can follow changes to your OS default. If you change the OS default while Bragi is already listening, select **Refresh List** in Audio Input to reopen the stream.
- **A specific input** selects one detected device through one audio API. Bragi remembers this choice while that endpoint remains available. The same physical interface may appear more than once when the operating system exposes it through different APIs; those routes remain separate because their latency, channel support, and compatibility can differ.

The recommended list puts **System Default** first, then your saved route, then prioritizes ASIO on Windows without selecting it automatically. **Show all available inputs** reveals every detected driver/API endpoint, including entries normally collapsed as duplicate labels within the same API. Use this when the recommended list does not show the route you need.

**Show technical details** displays information about the currently selected route, such as its audio API, available input channels, native sample rate, and PortAudio device index. This is diagnostic information, not another device-selection mode. The developer diagnostics option is separate and controls verbose terminal logging.

If you do not see the input you expect, check that the device is connected, powered on, and recognized by your operating system. Then refresh the list. Available devices and APIs depend on the operating system, installed drivers, and hardware.

### ASIO on Windows

Bragi supports compatible ASIO audio interfaces on Windows. You must have the interface's ASIO driver installed.

When you select an ASIO device, you can choose which input channels Bragi uses:

- **Mono:** choose one input channel.
- **Stereo:** choose two different input channels. Bragi averages the selected pair to mono for pitch detection.

The available channels depend on the selected interface and its driver. Bragi remembers the channel selection separately for each ASIO device.

ASIO is optional. You can also use other supported audio inputs listed by your system.

### Getting a clear signal

For reliable pitch detection:

- Set the input level high enough for Bragi to hear the instrument, but avoid clipping.
- Play one clear note at a time when using Tuner or Single Note mode.
- Mute strings that are not part of the exercise.
- Avoid heavy distortion or effects while tuning or checking individual notes.
- If Bragi does not detect your playing, check the selected input and signal level first.

Chord modes use a different analysis method from single-note tracking, so their results may vary with the instrument, effects, and input quality.

---

## Installation

Download the installer or archive for your operating system from the [Bragi Releases page](https://github.com/RunicAudio/Bragi/releases). Do not use the source-code ZIP as an installer.

### Windows

1. Download the Windows installer.
2. Run the installer and follow the prompts.
3. Open Bragi from the Start menu or the desktop shortcut, if selected.

Windows may show a SmartScreen warning for an application that does not have an established signing reputation. Before proceeding, make sure the installer came from the official Bragi Releases page.

### macOS

1. Download and open the macOS DMG.
2. Drag Bragi into your Applications folder.
3. Eject the DMG.
4. Open Bragi from Applications.

Depending on your macOS security settings and the signing status of the release, macOS may show a security warning. Only use a copy downloaded from the official Bragi Releases page.

### Linux

1. Download the Linux archive.
2. Extract it.
3. Run the Bragi executable from the extracted folder.

On Debian- or Ubuntu-based systems, live audio input may require the PortAudio runtime:

```bash
sudo apt update
sudo apt install libportaudio2
```

Linux audio availability depends on your distribution, installed audio services, and device permissions. Ear Training does not require a connected instrument.

---

## Current Limitations

Bragi is a practice and learning tool. The following points describe what the current version does:

- Single-note pitch tracking is designed for one note at a time.
- Strummed chord recognition checks for the chord's notes; it does not identify exact fingering, string order, or voicing.
- Arpeggio recognition checks the chord notes detected over a short period. It does not grade the exact picking pattern or rhythm.
- Scale Recognition checks each prompted note individually.
- Audio inputs and available driver options depend on your operating system and hardware.
- ASIO support is available on Windows when a compatible ASIO driver is installed.
- Windows is the primary environment for audio-device development and testing. Audio compatibility on macOS and Linux can vary by system.
- The Vocal Trainer currently provides playable Freshman exercises; guided exercise workspaces for Sophomore, Junior, and Senior are not yet available.
- Study keyboard exploration does not currently accept external MIDI input or maintain keyboard-specific exercise scores.
- Android and iOS are not current release targets.

---

## Development

Bragi is built with Python and Flet. SoundDevice and PortAudio provide audio input, and NumPy supports the audio analysis used for pitch and chord recognition. The fretboard engine calculates note positions from the active instrument tuning, and the fretboard visualizer displays those positions as a layered SVG graphic. SQLite stores player profiles, instrument settings, practice results, Ear Training progress, and Vocal Trainer progression and best exercise scores.

To run the automated tests from a development checkout:

```bash
python -m pip install -e .
python -m pip install pytest
pytest -q
```

The repository uses GitHub Actions to test changes and build release packages for supported desktop platforms.

---

## Project Use and License

Bragi is developed and maintained by Arthur Belanger under RunicAudio.

The repository is publicly visible so users and invited testers can inspect the project, report problems, and help test releases. **Public access does not make Bragi open-source software.**

Unless written permission is provided by the creator and owner, you may not copy, modify, sell, redistribute, sublicense, or use Bragi or its source code for other purposes.

For permission requests, contact the project owner through the [RunicAudio GitHub profile](https://github.com/RunicAudio).

**Copyright © 2026 Arthur Belanger. All rights reserved.**
