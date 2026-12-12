# Valve · Trumpet Practice for Anki

Practice a score at a chosen tempo, listen back, and keep your fastest clean take for each exercise. Valve adds a metronome and microphone controls to **Valve Practice Sheet** cards in Anki Desktop.

## Install

1. Build the add-on below or use an existing `Valve-Trumpet-Practice.ankiaddon` package.
2. In Anki Desktop, choose **Tools → Add-ons → Install from file** and restart Anki.
3. For a first installation, select **Tools → Set up Valve trumpet practice**. Add a Valve Practice Sheet note and paste a score image into Sheet. Existing cards need no reimport.

## Practice

Set the BPM and press **Record**. Count two groups of four and play on the ninth click. Stay on the same side of the card through the count-in. Headphones help keep the click out of the microphone.

Press **Stop take** to listen back. Grade the latest take at the recorded tempo. Good and Easy count as clean. Ties keep the previous best. Other takes remain available until you leave the reviewer. Your highest clean tempo can differ from your best recording if you practice without recording.

When you grade older cards, Valve consolidates its recording entries. Old WAV files remain in Anki media. Back up your collection with media before cleaning up unused files.

Use Category to group exercises with comparable beat units and subdivisions. On eligible reviews, Valve can shorten the next interval based on clean tempo progress relative to peers. See [the bundled guide](src/README.txt) for details.

## Build and test

Run from the repository root with Python 3.11+ and Node.js 18+. No third-party packages are needed for these commands.

```sh
python -m tests.retention
node tests/count_in.js
python build.py
```

The installer is written to `dist/Valve-Trumpet-Practice.ankiaddon`. The tests simulate Anki and the Web Audio clock. Check microphone latency and playback in Anki Desktop with your own audio device.

## Source

- `src/__init__.py` registers Anki hooks and manages practice sessions and saved takes.
- `src/controls.html` implements the reviewer controls and count-in.
- `src/capture.py` records WAV audio through Qt.
- `src/tempo.py` computes tempo evidence and interval adjustments.
