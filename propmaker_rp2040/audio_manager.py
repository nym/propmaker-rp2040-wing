"""
Audio manager for WAV playback and tone generation.

Uses audiomixer with 2 voices through I2S to the MAX98357 amp:
  Voice 0: WAV file playback (audiocore.WaveFile)
  Voice 1: Tone generation (synthio.Synthesizer)

Both can play simultaneously. WAV files must be 22050 Hz, 16-bit, mono, signed PCM.
"""

import os
import audiocore
import audiobusio
import audiomixer
import synthio
import board


# Sample rate must match WAV files
SAMPLE_RATE = 22050


class AudioManager:
    """Manages WAV playback and tone generation through I2S."""

    def __init__(self):
        # I2S output to MAX98357
        self._i2s = audiobusio.I2SOut(
            board.I2S_BIT_CLOCK,
            board.I2S_WORD_SELECT,
            board.I2S_DATA,
        )

        # Mixer: 2 voices, matching WAV format
        self._mixer = audiomixer.Mixer(
            voice_count=2,
            sample_rate=SAMPLE_RATE,
            channel_count=1,
            bits_per_sample=16,
            samples_signed=True,
            buffer_size=2048,
        )
        self._i2s.play(self._mixer)

        # Synthesizer for tone generation on voice 1
        self._synth = synthio.Synthesizer(
            sample_rate=SAMPLE_RATE,
            channel_count=1,
        )
        self._mixer.voice[1].play(self._synth)

        # State
        self._wav_file = None
        self._current_note = None
        self._tone_start = 0.0
        self._tone_duration = 0.0  # 0 = continuous
        self._volume = 0.5

        # Apply initial volume
        self._mixer.voice[0].level = self._volume
        self._mixer.voice[1].level = self._volume

    def play_wav(self, filename):
        """Play a WAV file from /sounds/ directory.

        Stops any currently playing WAV first.
        Raises OSError if file not found, ValueError on format issues.
        """
        self.stop_wav()

        path = "/sounds/" + filename
        # Check file exists
        os.stat(path)

        self._wav_file = open(path, "rb")
        wave = audiocore.WaveFile(self._wav_file)
        self._mixer.voice[0].play(wave)

    def play_tone(self, frequency, duration_ms=0):
        """Generate a tone at the given frequency.

        frequency: Hz (20-20000)
        duration_ms: milliseconds, 0 = continuous until stop_tone()
        """
        self.stop_tone()

        self._current_note = synthio.Note(frequency=frequency)
        self._synth.press(self._current_note)

        if duration_ms > 0:
            import time
            self._tone_start = time.monotonic()
            self._tone_duration = duration_ms / 1000.0
        else:
            self._tone_duration = 0.0

    def stop(self):
        """Stop all audio (WAV and tone)."""
        self.stop_wav()
        self.stop_tone()

    def stop_wav(self):
        """Stop WAV playback and close file handle."""
        self._mixer.voice[0].stop()
        if self._wav_file is not None:
            try:
                self._wav_file.close()
            except Exception:
                pass
            self._wav_file = None

    def stop_tone(self):
        """Stop tone generation."""
        if self._current_note is not None:
            self._synth.release(self._current_note)
            self._current_note = None
            self._tone_duration = 0.0

    def set_volume(self, level):
        """Set volume for both voices. level: 0-100."""
        self._volume = max(0.0, min(1.0, level / 100.0))
        self._mixer.voice[0].level = self._volume
        self._mixer.voice[1].level = self._volume

    @property
    def volume(self):
        """Current volume as 0-100 integer."""
        return int(self._volume * 100)

    def is_wav_playing(self):
        """Check if a WAV file is currently playing."""
        return self._mixer.voice[0].playing

    def check_wav_completion(self):
        """Check if WAV playback just finished. Returns True once on completion."""
        if self._wav_file is not None and not self._mixer.voice[0].playing:
            try:
                self._wav_file.close()
            except Exception:
                pass
            self._wav_file = None
            return True
        return False

    def check_tone_timeout(self, now):
        """Check if a timed tone has expired. Returns True if tone was stopped."""
        if self._current_note is not None and self._tone_duration > 0:
            if (now - self._tone_start) >= self._tone_duration:
                self.stop_tone()
                return True
        return False
