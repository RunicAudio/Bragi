# Bragi

**Learn your fretboard, improve your pitch, and train your musical ear.**

Bragi is a desktop practice app for guitar and other fretted instruments. It brings together tools for learning notes across the fretboard, checking your tuning, practising chords and scales, and recognizing musical sounds by ear.

Bragi includes:

- **Trainer** — practise notes, chords, arpeggios, and scales with your instrument.
- **Tuner** — check the tuning of any string.
- **Ear Training** — practise identifying notes, intervals, and chords by listening.
- **Hint & Theory** — learn how notes, scales, and chords are put together.
- **Analytics** — review your practice results and progress.
- **Player profiles** — keep practice records separate for different players.

Bragi is designed primarily for guitar and other fretted-string instruments. Ear Training can also be used without an instrument connected.

**Current version: 1.0.1**

## What's New in v1.0.1

Since v1.0.0, Bragi has received improvements to audio setup, device compatibility, and the user interface.

- **More audio input choices:** select supported microphones, audio interfaces, and other input devices exposed by your computer.
- **General ASIO support on Windows:** use compatible ASIO audio interfaces without needing a specific brand or model.
- **ASIO input selection:** choose the physical mono input connected to your instrument.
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
5. **Start practising.** Open Trainer or Ear Training and choose an exercise.
6. **Review your progress.** Visit Analytics to see your results.

You need an audio input connected to your instrument to use Trainer and Tuner. **Ear Training does not require an instrument or microphone**; Bragi plays the questions for you.

### Need more help?

Open the **Help** dialog inside Bragi for a guide to the main screens and controls. It explains how to use Trainer, Tuner, Ear Training, Analytics, player profiles, instrument settings, and audio setup.

Active Recall also has its own **Answer Guide**, which explains how to enter answers.

---

## Features

### Home

Home is the starting point for the main practice tools. Use the navigation controls to open Trainer, Tuner, Ear Training, or Analytics.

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

### Tuner

Tuner is a chromatic tuner. It listens to your selected audio input and shows the nearest note, its pitch, and how far it is from the correct pitch.

1. Open Tuner.
2. Play one open string at a time.
3. Check the note name and cents reading.
4. Adjust the tuning peg until the needle is near the centre and the display indicates **IN TUNE**.
5. Repeat for each string.

A negative cents reading means the note is flat. A positive reading means it is sharp. For a steady reading, let one note ring clearly and mute the other strings.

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

**Testing mode:** all four levels are open so students can try any difficulty without unlocking them first. Bragi still records progress milestones (20 attempts with at least 16 correct answers), but those milestones do not restrict access. Level locks may be introduced if Bragi is prepared for a public curriculum release.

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

Bragi supports multiple player profiles on one installation. Each profile has its own practice history and progress, including Trainer results, Ear Training results, XP, streaks, badges, and instrument settings.

Use **Players** to create, select, rename, reset, or delete a profile. Resetting a profile clears its practice progress while keeping the profile and its instrument configuration.

Select the correct profile before practising so your results are saved in the right place.

### Instruments and tuning

Bragi includes standard configurations for:

| Instrument | Standard configuration |
|---|---|
| Guitar | Six-string standard tuning |
| Bass | Four-string standard tuning |
| Ukulele | Standard high-G tuning |
| Baritone ukulele | Standard baritone tuning |
| Banjo | Standard five-string tuning |

To change your setup:

1. Open **Config**.
2. Choose an instrument.
3. Select **Standard** or **Custom** tuning.
4. For a custom setup, choose the number of strings and enter the note and octave for each string.
5. Set the fret count if needed.
6. Save the configuration.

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

Bragi starts with your computer's default input device. You can select another detected input, and Bragi will remember your choice while that device remains available.

If you do not see the input you expect, check that the device is connected, powered on, and recognized by your operating system. **Show advanced devices** displays additional driver entries that may help when troubleshooting.

### Which input signal should I choose?

Choose the input that receives the sound from your instrument or microphone. The device name should match the hardware your cable or microphone is connected to—not your speakers or an output device.

| Your setup | What to select |
|---|---|
| Guitar or bass plugged into an audio interface | Select the audio interface's input device. If ASIO is available, select the matching **Mono — Input N** channel for the physical socket your instrument uses. |
| Microphone plugged into an audio interface | Select the interface's input device and the mono channel connected to that microphone. |
| USB microphone | Select the device named after the USB microphone. |
| Computer's built-in microphone | Select **Microphone**, **Microphone Array**, or the equivalent built-in input. |
| Instrument connected through a different supported input device | Select the endpoint that actually receives that instrument signal. |

**Do not normally select** Speakers, Headphones, Output, Loopback, Stereo Mix, or a monitor endpoint. Those capture or play computer audio rather than the direct instrument input. Use one only if you intentionally route your instrument signal through it.

### Windows device names

The same physical interface may appear more than once because Windows exposes it through different audio drivers:

- **ASIO** — the interface manufacturer's dedicated driver. Prefer this when it is installed and working correctly; it allows Bragi to select a specific physical input channel.
- **WASAPI** — Windows' standard audio interface. Use this when ASIO is unavailable or you prefer the Windows audio path.
- **DirectSound, MME, or WDM-KS** — alternate Windows audio paths. Try one if another driver entry does not provide a usable signal.

Start with the device entry that matches your interface and produces a clear response in the **Live Input Test**. If the same interface appears under several driver names, they are different ways of accessing the hardware; they are not separate physical sockets.

### ASIO input channels on Windows

Bragi supports compatible ASIO audio interfaces on Windows. You must have the interface's ASIO driver installed. The channel list uses the driver's input numbering. Match the number to the physical input socket your instrument is plugged into; check the interface's control panel or manual if its numbering is unclear.

For normal guitar, bass, or microphone use, choose **Mono — Input N** for the socket carrying your signal. Bragi currently analyses the first selected channel; choosing a **Stereo** pair does not combine both channels into a mono signal. For reliable pitch detection, select the single mono input that contains your instrument.

If you use a non-ASIO device, Bragi analyses the first input channel exposed by that device. If your instrument is plugged into a different channel and no channel selector is available, use the device's ASIO driver if supported or change the input routing in the interface's own control software.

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
- Android and iOS are not current release targets.

---

## Development

Bragi is built with Python and Flet. The project uses SoundDevice and PortAudio for audio input, NumPy for audio processing, and SQLite for local player profiles and practice records.

To run the automated tests from a development checkout:

```bash
python -m pip install -e .
python -m pip install pytest
pytest -q
```

The repository uses GitHub Actions to test changes and build release packages for supported desktop platforms.

---

## Project Use and License

Bragi is developed and maintained by Arthur Bélanger under RunicAudio.

The repository is publicly visible so users and invited testers can inspect the project, report problems, and help test releases. **Public access does not make Bragi open-source software.**

Unless written permission is provided by the creator and owner, you may not copy, modify, sell, redistribute, sublicense, or use Bragi or its source code for other purposes.

For permission requests, contact the project owner through the [RunicAudio GitHub profile](https://github.com/RunicAudio).

**Copyright © 2026 Arthur Bélanger. All rights reserved.**
