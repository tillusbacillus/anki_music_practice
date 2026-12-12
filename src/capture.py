"""Microphone capture for the desktop reviewer. PCM is streamed to a temporary file."""
import tempfile
import wave
from pathlib import Path


class Capture:
    def __init__(self):
        from PyQt6.QtCore import QFile, QIODevice
        from PyQt6.QtMultimedia import QAudioFormat, QAudioSource, QMediaDevices, QAudio
        device = QMediaDevices.defaultAudioInput()
        if device.isNull():
            raise RuntimeError("No audio input is available. Check the system microphone setting.")
        fmt = device.preferredFormat()
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        if not device.isFormatSupported(fmt):
            raise RuntimeError("The default microphone does not support 16-bit PCM at its preferred rate.")
        self.rate = fmt.sampleRate()
        self.channels = fmt.channelCount()
        self.temp = tempfile.TemporaryDirectory(prefix="valve-")
        self.raw = Path(self.temp.name) / "take.pcm"
        self.file = QFile(str(self.raw))
        if not self.file.open(QIODevice.OpenModeFlag.WriteOnly):
            self.temp.cleanup()
            raise RuntimeError("Could not open a temporary recording file.")
        self.source = QAudioSource(device, fmt)
        self.source.start(self.file)
        if self.source.error() != QAudio.Error.NoError:
            self.close()
            raise RuntimeError("Could not start recording. Check microphone access for Anki.")

    def close(self):
        self.source.stop()
        self.file.close()
        self.temp.cleanup()

    def wav(self):
        self.source.stop()
        self.file.close()
        size = self.raw.stat().st_size
        if size < 2 * self.channels:
            raise RuntimeError("The microphone returned an empty take.")
        target = self.raw.with_suffix(".wav")
        with self.raw.open("rb") as raw, wave.open(str(target), "wb") as out:
            out.setparams((self.channels, 2, self.rate, 0, "NONE", ""))
            while chunk := raw.read(262144):
                out.writeframesraw(chunk)
        return target

