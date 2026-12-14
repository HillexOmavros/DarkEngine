import pytest

from darkengine import audio

RATE = audio.DEFAULT_SAMPLE_RATE


def test_note_numbers():
    assert audio.note_number("C4") == 60
    assert audio.note_number("A4") == 69
    assert audio.note_number("Eb3") == 51
    assert audio.note_number("F#2") == 42
    assert audio.note_number("c0") == 12
    with pytest.raises(ValueError):
        audio.note_number("H4")
    with pytest.raises(ValueError):
        audio.note_number("4C")


def test_frequencies():
    assert audio.note_frequency("A4") == pytest.approx(440.0)
    assert audio.note_frequency("A3") == pytest.approx(220.0)
    assert audio.midi_frequency(60) == pytest.approx(261.6256, abs=1e-3)


def test_tone_length_and_amplitude():
    quiet = audio.tone(440, 0.5, volume=0.3, sample_rate=RATE)
    assert len(quiet) == RATE // 2
    assert max(map(abs, quiet)) <= 0.3 + 1e-9
    loud = audio.tone(440, 0.5, volume=1.0, sample_rate=RATE)
    assert max(map(abs, loud)) == pytest.approx(1.0, abs=1e-9)
    assert audio.tone(440, 0.0) == []
    assert audio.silence(0.25, RATE) == [0.0] * (RATE // 4)


def test_tone_glide_and_vibrato():
    glide = audio.tone(200, 0.5, end_frequency=800, sample_rate=RATE)
    assert len(glide) == RATE // 2
    plain = audio.tone(200, 0.5, sample_rate=RATE)
    assert glide[-1] != plain[-1]  # the pitch actually moved
    wobble = audio.tone(440, 0.3, vibrato=0.05, sample_rate=RATE)
    assert max(map(abs, wobble)) <= 1.0 + 1e-9


def test_unknown_wave_raises():
    with pytest.raises(ValueError, match="unknown wave"):
        audio.tone(440, 0.1, wave="squareplus")


def test_noise_is_bounded_and_seeded():
    a = audio.noise(0.2, seed=5, sample_rate=RATE)
    b = audio.noise(0.2, seed=5, sample_rate=RATE)
    c = audio.noise(0.2, seed=6, sample_rate=RATE)
    assert a == b and a != c
    assert max(map(abs, a)) <= 1.0
    assert len(a) == int(0.2 * RATE)


def test_mix_delay_gain_normalize():
    a = [0.5] * 10
    b = [0.5] * 5
    mixed = audio.mix(a, b)
    assert len(mixed) == 10
    assert mixed[0] == pytest.approx(1.0) and mixed[9] == pytest.approx(0.5)
    assert audio.mix() == []
    delayed = audio.delay(b, 0.1, RATE)
    assert delayed[: RATE // 10] == [0.0] * (RATE // 10)
    assert audio.gain(a, 0.2)[0] == pytest.approx(0.1)
    normalized = audio.normalize([0.2, 1.2], peak=0.8)
    assert normalized[1] == pytest.approx(0.8)  # scaled down to the peak
    assert normalized[0] == pytest.approx(0.8 / 6)
    assert audio.normalize([0.1], peak=0.8) == [0.1]  # quieter audio is left alone


def test_pattern_events():
    events = audio.pattern_events("C4 - . G4 | B3 - -")
    assert events == [(0, "C4", 2), (3, "G4", 1), (4, "B3", 3)]
    assert audio.pattern_steps("C4 - . G4") == 4
    assert audio.pattern_events(". . .") == []  # rests produce no events


def test_render_song_and_track_validation():
    song = audio.Song(
        120,
        [
            audio.Track("C4 - - - E4 - - -", volume=0.3, decay=0.3),
            audio.Track("C2 - - - C2 - - -", wave="triangle", volume=0.4),
            audio.Track("K . H . S . H .", wave="drums"),
        ],
        steps_per_beat=2,
    )
    rendered = audio.render_song(song, RATE)
    seconds = len(rendered) / RATE
    assert seconds == pytest.approx(2.0, abs=0.01)  # 16 steps / 2 per beat at 120 bpm
    assert max(map(abs, rendered)) <= 1.6  # tracks sum up; to_wav clamps later
    with pytest.raises(ValueError, match="same"):
        audio.render_song(audio.Song(120, [audio.Track("C4 -"), audio.Track("C4")]), RATE)
    kick = audio.drum_sound("K", RATE)
    assert kick and max(map(abs, kick)) <= 1.0
    with pytest.raises(ValueError, match="unknown drum"):
        audio.drum_sound("X", RATE)


def test_wav_bytes_layout():
    samples = [0.0, 0.5, -0.5]
    blob = audio.to_wav_bytes(samples, RATE)
    assert len(blob) == 44 + len(samples) * 2
    assert blob[:4] == b"RIFF" and blob[8:12] == b"WAVE" and blob[36:40] == b"data"


class DummyMixer:
    """Stands in for the mixer when there is no sound device."""

    def __init__(self):
        self.sounds = []


def test_audio_object_without_device():
    player = audio.Audio(enabled=False)
    assert not player.enabled
    player.add("jump", [0.1, -0.1])  # no-op without a device
    player.play("jump")  # silent and safe
    player.play_music([0.0], 0.5)
    player.stop_music()
    player.set_muted(True)
    player.stop_all()
    assert player.sounds == {}
