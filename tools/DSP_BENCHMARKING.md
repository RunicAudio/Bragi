# Bragi DSP Benchmarking

# Created by Arthur Belanger
# GitHub: https://github.com/RunicAudio
# Project: https://github.com/RunicAudio/Bragi
# Public repository access is provided for student testing only.
# Bragi is not open-source software. Use, sale, or redistribution requires
# written permission from Arthur Belanger, the creator and owner.
# Copyright (c) 2027 Arthur Belanger. All rights reserved.

## Synthetic benchmark

Run the repeatable synthetic comparison from the repository root:

```powershell
python tools/benchmark_dsp_chroma_backends.py
```

This is useful for controlled regression comparisons, but it does not model all
real guitar recordings.

## Recorded-corpus benchmark

The benchmark can also evaluate labeled recordings. Keep recordings and the
manifest outside the repository so personal audio is not accidentally committed.
For example, create a local folder at `$env:USERPROFILE\BragiDSPCorpus`.

Create a `manifest.json` in that folder:

```json
{
  "start_seconds": 0.15,
  "clips": [
    {
      "file": "c_major_clean.wav",
      "label": "C major, clean DI, downstroke",
      "pitch_classes": [0, 4, 7]
    },
    {
      "file": "a_minor_amp.wav",
      "label": "A minor, clean amp, upstroke",
      "pitch_classes": [9, 0, 4]
    }
  ]
}
```

Then run:

```powershell
python tools/benchmark_dsp_chroma_backends.py --manifest "$env:USERPROFILE\BragiDSPCorpus\manifest.json"
```

Audio paths are resolved relative to the manifest. Librosa loads the audio as
mono and resamples it to 48 kHz for comparison. WAV is recommended. Each clip
must be long enough to contain at least one 4096-sample frame after the start
offset.

The benchmark extracts 4096-sample frames with a 2048-sample hop (50% overlap).
The default start offset is 150 ms, intended to reduce the influence of the
initial pick transient. Change `start_seconds` in the manifest if a recording
needs a longer or shorter settling period.

### Pitch-class labels

Use integers from 0 to 11:

| Pitch class | Value |
| --- | ---: |
| C | 0 |
| C# / Db | 1 |
| D | 2 |
| D# / Eb | 3 |
| E | 4 |
| F | 5 |
| F# / Gb | 6 |
| G | 7 |
| G# / Ab | 8 |
| A | 9 |
| A# / Bb | 10 |
| B | 11 |

List the distinct pitch classes that should be present in the recorded chord.
For example, C major is `[0, 4, 7]`; an inversion has the same pitch-class set.
Do not include harmonics as separate expected pitch classes.

### Recording protocol

For a useful first real-world dataset:

1. Record one chord per file, with roughly 1.5–3 seconds of stable sound.
2. Include major, minor, diminished, augmented, and power chords across several
   roots and fretboard positions.
3. Record separate takes for downstrokes and upstrokes where practical.
4. Include a small number of realistic imperfect takes: uneven string attack,
   partially muted strings, and sympathetic ringing.
5. Avoid clipping. Leave headroom and keep the recording chain/settings
   consistent within each capture group.
6. Keep clean direct recordings and amplified recordings as separately labeled
   conditions rather than mixing them without noting the source.

Start with 15–30 clearly labeled clips. Expand only after reviewing errors.
A clip's ground-truth label must reflect the notes that are intentionally
sounding; if an unintended string rings, either label the actual sounding set
or mark that take as an interference case and assess it separately.

### Interpreting results

Compare pitch-class F1 and exact-set accuracy first, then processing time.
Review precision and recall separately: false positives and missed chord tones
are different failure modes. Treat the recorded results as evidence about the
specific capture conditions, not as proof of universal performance.

The tool compares the native Bragi chromagram with librosa `chroma_stft`.
It is an evaluation utility only; it does not change Bragi's runtime backend or
add librosa to the application dependencies.
