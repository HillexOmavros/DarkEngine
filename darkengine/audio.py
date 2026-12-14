"""Chiptune sounds and music, synthesised from numbers.

No audio files are needed: effects are short waveforms and music is written as
note patterns, all rendered into 16-bit samples with nothing but the standard
library::

    from darkengine.audio import Audio, Song, Track, render_song, tone

    audio = Audio()
    audio.add("jump", tone(330, 0.12, end_frequency=660, duty=0.25, volume=0.4))
    audio.play("jump")

    theme = Song(120, [
        Track("C5 - E5 - G5 - - -", duty=0.25, volume=0.35, decay=0.4),
        Track("C3 - C2 - C3 - C2 -", wave="triangle", volume=0.5),
        Track("K . H . S . H . K . H . S . H H", wave="drums"),
    ])
    audio.play_music(render_song(theme, audio.sample_rate))

Waveforms are ``square`` (with adjustable ``duty``), ``triangle``, ``saw`` and
``sine``. Sample values are floats in ``-1..1``.

Pattern notation (all tracks of a song must have the same number of steps):
``C4`` plays a note for one step, ``-`` stretches the previous note by one
more step, ``.`` is a rest, ``|`` separates bars for readability and is
ignored. On a ``drums`` track the tokens are ``K`` (kick), ``S`` (snare) and
``H`` (hi-hat).
"""

from __future__ import annotations

import math
import re
import struct
from array import array
from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from itertools import accumulate, repeat
from operator import mul

import pygame

DEFAULT_SAMPLE_RATE = 22050

_TABLE_BITS = 8
_TABLE_SIZE = 1 << _TABLE_BITS
_PHASE_BITS = 24
_PHASE_SHIFT = _PHASE_BITS - _TABLE_BITS
_PHASE_MASK = (1 << _PHASE_BITS) - 1
_INDEX_MASK = _TABLE_SIZE - 1

_NOTE_OFFSETS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NOTE_NAME = re.compile(r"^([A-Ga-g])([#b]?)(-?\d+)$")

_tables: dict[tuple[str, float], list[float]] = {}
_drums: dict[tuple[str, int], list[float]] = {}


# --------------------------------------------------------------------- notes

def note_number(name: str) -> int:
    """MIDI number of a note such as ``C4`` (60), ``A4`` (69) or ``Eb3`` (51)."""
    match = _NOTE_NAME.match(name.strip())
    if match is None:
        raise ValueError(f"bad note name {name!r}; expected something like 'C4' or 'F#2'")
    letter, accidental, octave = match.groups()
    number = 12 * (int(octave) + 1) + _NOTE_OFFSETS[letter.upper()]
    if accidental == "#":
        number += 1
    elif accidental == "b":
        number -= 1
    return number


def note_frequency(name: str) -> float:
    """Frequency in hertz of a note name (A4 is 440 Hz)."""
    return midi_frequency(note_number(name))


def midi_frequency(number: int) -> float:
    return 440.0 * 2.0 ** ((number - 69) / 12.0)


# ---------------------------------------------------------------- synthesis

def tone(
    frequency: float,
    duration: float,
    *,
    end_frequency: float | None = None,
    wave: str = "square",
    duty: float = 0.5,
    volume: float = 0.5,
    attack: float = 0.002,
    decay: float | None = None,
    release: float = 0.01,
    vibrato: float = 0.0,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> list[float]:
    """A single note.

    ``frequency`` glides to ``end_frequency`` (if given) over the note's
    length. ``attack``, ``decay`` and ``release`` shape the loudness: a
    linear fade-in of ``attack`` seconds, an exponential fade with time
    constant ``decay`` (``None`` holds the volume), and a linear fade-out
    over the last ``release`` seconds. ``vibrato`` is a wobble depth such as
    ``0.01`` for one percent at 6 Hz.
    """
    count = max(0, int(duration * sample_rate))
    if count == 0:
        return []
    table = [value * volume for value in _wavetable(wave, duty)]
    env = _envelope(count, attack, decay, release, sample_rate)

    if end_frequency is None and vibrato == 0.0:
        step = int(frequency / sample_rate * (1 << _PHASE_BITS))
        return [table[((k * step) >> _PHASE_SHIFT) & _INDEX_MASK] * env[k] for k in range(count)]

    samples: list[float] = []
    phase = 0
    pitch = float(frequency)
    glide = (end_frequency / frequency) ** (1.0 / count) if end_frequency is not None and frequency > 0 else 1.0
    unit = (1 << _PHASE_BITS) / sample_rate
    for k in range(count):
        wobble = 1.0 + vibrato * math.sin(2.0 * math.pi * 6.0 * k / sample_rate)
        samples.append(table[(phase >> _PHASE_SHIFT) & _INDEX_MASK] * env[k])
        phase = (phase + int(pitch * wobble * unit)) & _PHASE_MASK
        pitch *= glide
    return samples


def noise(
    duration: float,
    *,
    clock: float = 8000.0,
    volume: float = 0.5,
    decay: float | None = None,
    release: float = 0.005,
    seed: int = 1,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> list[float]:
    """Hiss from a 15-bit shift register (the classic console noise generator).

    ``clock`` is how often the generator advances: high values hiss, low
    values rumble. Different ``seed`` values give different noise.
    """
    count = max(0, int(duration * sample_rate))
    env = _envelope(count, 0.0, decay, release, sample_rate)
    register = (seed & 0x7FFF) or 1
    advance = clock / sample_rate
    phase = 0.0
    current = 1.0
    samples: list[float] = []
    for k in range(count):
        phase += advance
        while phase >= 1.0:
            phase -= 1.0
            bit = (register ^ (register >> 1)) & 1
            register = (register >> 1) | (bit << 14)
            current = 1.0 if register & 1 else -1.0
        samples.append(current * env[k] * volume)
    return samples


def mix(*tracks: Sequence[float]) -> list[float]:
    """Add tracks of different lengths together, padding the shorter ones with silence."""
    length = max((len(track) for track in tracks), default=0)
    total = [0.0] * length
    for track in tracks:
        padded = list(track) + [0.0] * (length - len(track))
        total = [a + b for a, b in zip(total, padded)]
    return total


def silence(duration: float, sample_rate: int = DEFAULT_SAMPLE_RATE) -> list[float]:
    return [0.0] * max(0, int(duration * sample_rate))


def delay(samples: Sequence[float], seconds: float, sample_rate: int = DEFAULT_SAMPLE_RATE) -> list[float]:
    """``samples`` preceded by ``seconds`` of silence."""
    return [0.0] * max(0, int(seconds * sample_rate)) + list(samples)


def gain(samples: Sequence[float], amount: float) -> list[float]:
    return [sample * amount for sample in samples]


def normalize(samples: Sequence[float], peak: float = 0.9) -> list[float]:
    """Scale so the loudest sample is at ``peak`` (audio that is quieter is left alone)."""
    loudest = max((abs(sample) for sample in samples), default=0.0)
    if loudest <= peak or loudest == 0.0:
        return list(samples)
    scale = peak / loudest
    return [sample * scale for sample in samples]


def to_wav_bytes(samples: Sequence[float], sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    """Encode mono 16-bit PCM WAV data (the format ``pygame.mixer.Sound`` reads)."""
    pcm = array("h", (int(max(-1.0, min(1.0, sample)) * 32767) for sample in samples))
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(pcm) * 2, b"WAVE",
        b"fmt ", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16,
        b"data", len(pcm) * 2,
    )
    return header + pcm.tobytes()


def _wavetable(wave: str, duty: float) -> list[float]:
    key = (wave, duty)
    table = _tables.get(key)
    if table is None:
        size = _TABLE_SIZE
        if wave == "square":
            high = int(size * min(max(duty, 0.0), 1.0))
            offset = 2.0 * duty - 1.0  # remove the DC bias of uneven pulses
            raw = [1.0 - offset if k < high else -1.0 - offset for k in range(size)]
            peak = max(abs(value) for value in raw) or 1.0
            table = [value / peak for value in raw]
        elif wave == "triangle":
            table = [4.0 * abs((k + 0.5) / size - 0.5) - 1.0 for k in range(size)]
        elif wave == "saw":
            table = [2.0 * (k + 0.5) / size - 1.0 for k in range(size)]
        elif wave == "sine":
            table = [math.sin(2.0 * math.pi * (k + 0.5) / size) for k in range(size)]
        else:
            raise ValueError(f"unknown wave {wave!r}; use square, triangle, saw or sine")
        _tables[key] = table
    return table


def _envelope(count: int, attack: float, decay: float | None, release: float, sample_rate: int) -> list[float]:
    attack_n = min(count, int(attack * sample_rate))
    sustain = count - attack_n
    if decay and sustain > 0:
        factor = math.exp(-1.0 / (decay * sample_rate))
        body = list(accumulate(repeat(factor, sustain), mul, initial=1.0))[:sustain]
    else:
        body = [1.0] * sustain
    env = [k / attack_n for k in range(attack_n)] + body if attack_n else body
    release_n = min(count, int(release * sample_rate))
    for j in range(release_n):
        env[count - release_n + j] *= (release_n - j) / release_n
    return env


# -------------------------------------------------------------------- songs

@dataclass(frozen=True)
class Track:
    """One instrument line of a song. See the module docstring for the pattern notation."""

    pattern: str
    wave: str = "square"
    duty: float = 0.5
    #: Loudness of tonal tracks (samples are ``-1..1``, so 0.2..0.5 is typical);
    #: for ``drums`` it scales the built-in drum sounds.
    volume: float = 0.4
    attack: float = 0.004
    decay: float | None = None
    release: float = 0.02


@dataclass(frozen=True)
class Song:
    bpm: float
    tracks: Sequence[Track]
    #: Pattern steps per beat; 4 means sixteenth notes.
    steps_per_beat: int = 4


def pattern_steps(pattern: str) -> int:
    """Number of steps in a pattern string."""
    return len(pattern.replace("|", " ").split())


def pattern_events(pattern: str) -> list[tuple[int, str, int]]:
    """``(start_step, token, length_in_steps)`` for every note or drum hit."""
    tokens = pattern.replace("|", " ").split()
    events: list[tuple[int, str, int]] = []
    for index, token in enumerate(tokens):
        if token in (".", "-"):
            continue
        length = 1
        while index + length < len(tokens) and tokens[index + length] == "-":
            length += 1
        events.append((index, token, length))
    return events


def drum_sound(kind: str, sample_rate: int = DEFAULT_SAMPLE_RATE) -> list[float]:
    """The built-in ``K`` (kick), ``S`` (snare) or ``H`` (hi-hat) sample."""
    key = (kind, sample_rate)
    sound = _drums.get(key)
    if sound is None:
        if kind == "K":
            sound = tone(150, 0.12, end_frequency=45, wave="sine", volume=0.9,
                         attack=0.001, decay=0.05, sample_rate=sample_rate)
        elif kind == "S":
            sound = mix(
                noise(0.14, clock=9000, volume=0.45, decay=0.04, seed=7, sample_rate=sample_rate),
                tone(190, 0.08, wave="triangle", volume=0.35, decay=0.03, sample_rate=sample_rate),
            )
        elif kind == "H":
            sound = noise(0.04, clock=22000, volume=0.18, decay=0.01, seed=3, sample_rate=sample_rate)
        else:
            raise ValueError(f"unknown drum {kind!r}; use K (kick), S (snare) or H (hi-hat)")
        _drums[key] = sound
    return sound


def render_song(song: Song, sample_rate: int = DEFAULT_SAMPLE_RATE) -> list[float]:
    """Render every track of ``song`` and mix them into one loopable buffer."""
    patterns = [song_track.pattern.replace("|", " ").split() for song_track in song.tracks]
    lengths = {len(pattern) for pattern in patterns}
    if len(lengths) != 1 or 0 in lengths:
        raise ValueError(f"all song tracks must have the same, non-zero number of steps, got {sorted(lengths)}")
    total_steps = lengths.pop()
    step_seconds = 60.0 / song.bpm / song.steps_per_beat
    total = int(round(total_steps * step_seconds * sample_rate))
    out = [0.0] * total

    for track, pattern in zip(song.tracks, patterns):
        for start, token, length in pattern_events(" ".join(pattern)):
            begin = int(round(start * step_seconds * sample_rate))
            end = int(round((start + length) * step_seconds * sample_rate))
            if track.wave == "drums":
                samples = gain(drum_sound(token, sample_rate), track.volume)
            else:
                samples = tone(
                    note_frequency(token), (end - begin) / sample_rate,
                    wave=track.wave, duty=track.duty, volume=track.volume,
                    attack=track.attack, decay=track.decay, release=track.release,
                    sample_rate=sample_rate,
                )
            stop = min(total, begin + len(samples))
            out[begin:stop] = [a + b for a, b in zip(out[begin:stop], samples)]
    return out


# ----------------------------------------------------------------- playback

class Audio:
    """Plays sounds and looping music through pygame's mixer.

    If the machine has no sound device the object stays usable but silent:
    ``enabled`` is ``False`` and every method does nothing.
    """

    def __init__(self, enabled: bool = True, sample_rate: int = DEFAULT_SAMPLE_RATE, channels: int = 16) -> None:
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.enabled = False
        self.muted = False
        self.sample_rate = sample_rate
        self._music: pygame.mixer.Sound | None = None
        self._music_volume = 0.5
        if not enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=sample_rate, size=-16, channels=2, buffer=512)
            actual = pygame.mixer.get_init()
            if actual:
                self.sample_rate = actual[0]  # render at the device rate: no resampling
            pygame.mixer.set_num_channels(channels)
            self.enabled = True
        except pygame.error:
            self.enabled = False

    def add(self, name: str, samples: Sequence[float]) -> None:
        """Register ``samples`` as the sound effect called ``name``."""
        if self.enabled:
            self.sounds[name] = self._sound(samples)

    def play(self, name: str, volume: float = 1.0) -> None:
        sound = self.sounds.get(name)
        if sound is not None and not self.muted:
            sound.set_volume(max(0.0, min(1.0, volume)))
            sound.play()

    def play_music(self, samples: Sequence[float], volume: float = 0.5) -> None:
        """Loop ``samples`` forever, replacing any music that was playing."""
        if not self.enabled:
            return
        self.stop_music()
        self._music_volume = volume
        self._music = self._sound(samples)
        self._music.set_volume(0.0 if self.muted else volume)
        self._music.play(loops=-1)

    def stop_music(self) -> None:
        if self._music is not None:
            self._music.stop()
            self._music = None

    def stop_all(self) -> None:
        if self.enabled:
            pygame.mixer.stop()

    def set_muted(self, muted: bool) -> None:
        self.muted = muted
        if self._music is not None:
            self._music.set_volume(0.0 if muted else self._music_volume)

    def _sound(self, samples: Sequence[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(file=BytesIO(to_wav_bytes(samples, self.sample_rate)))
