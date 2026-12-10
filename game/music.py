"""Musiques OrbeRush 100% générées (synthèse locale, aucune piste externe)."""
import array
import io
import math
import os
import random
import struct
import threading
import time

import pygame

SAMPLE_RATE = 22050
CACHE_VERSION = "rushwave-v2"
_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CACHE_DIR = os.path.join(_ROOT_DIR, ".music_cache")

_SINE_N = 2048
_SINE_MASK = _SINE_N - 1
_SINE = [math.sin(2.0 * math.pi * i / _SINE_N) for i in range(_SINE_N)]

NOTE = {
    "C2": 65.41, "D2": 73.42, "E2": 82.41, "F2": 87.31, "G2": 98.00, "A2": 110.00, "B2": 123.47,
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50, "D6": 1174.66, "E6": 1318.51, "G6": 1567.98,
}

_WAV_CACHE = {}
_SOUND_CACHE = {}
_CACHE_LOCK = threading.Lock()
_IN_FLIGHT = set()
_WORKER_QUEUE = []
_WORKER_COND = threading.Condition()
_WORKER_STARTED = False


def _clamp(sample):
    if sample > 32767:
        return 32767
    if sample < -32767:
        return -32767
    return int(sample)


def _finalize_audio(samples, headroom=0.78):
    """Filtre, limite le volume et lisse la boucle — sans hard-clip ni clic."""
    if not samples:
        return samples
    lp1 = 0.0
    lp2 = 0.0
    cut = 0.12
    filtered = [0] * len(samples)
    peak = 1
    for i, s in enumerate(samples):
        lp1 += cut * (s - lp1)
        lp2 += cut * (lp1 - lp2)
        v = int(lp2)
        filtered[i] = v
        a = v if v >= 0 else -v
        if a > peak:
            peak = a
    limit = 32767.0 * headroom
    scale = (limit / peak) if peak > limit else 1.0
    out = filtered
    if scale != 1.0:
        out = [0] * len(filtered)
        for i, s in enumerate(filtered):
            if (i & 4095) == 0:
                time.sleep(0)
            out[i] = _clamp(s * scale)
    n = min(96, len(out) // 8)
    if n > 2:
        target = out[0]
        for i in range(n):
            t = (i + 1) / n
            idx = len(out) - n + i
            out[idx] = int(out[idx] * (1.0 - t) + target * t)
    return out


def _envelope(i, count, attack=0.12, release=0.42):
    attack_n = max(1, int(count * attack))
    release_n = max(1, int(count * release))
    if attack_n + release_n > count:
        attack_n = max(1, count // 5)
        release_n = max(1, count - attack_n)
    if i < attack_n:
        x = i / attack_n
        return x * x * (3.0 - 2.0 * x)
    if i > count - release_n:
        x = max(0.0, (count - i) / release_n)
        return x * x
    return 1.0


def _oscillator(freq, t, wave, duty=0.5):
    phase = (freq * t) % 1.0
    if wave == "sine":
        s = math.sin(2.0 * math.pi * freq * t)
        s += 0.18 * math.sin(2.0 * math.pi * freq * 2 * t)
        return s
    if wave == "triangle":
        return 4.0 * abs(phase - 0.5) - 1.0
    if wave == "saw":
        return 2.0 * phase - 1.0
    if wave == "supersaw":
        s = 0.0
        for detune in (-0.08, 0.0, 0.08):
            p = (freq * (1.0 + detune) * t) % 1.0
            s += 2.0 * p - 1.0
        return s / 3.0
    if wave in ("pulse", "square"):
        return 1.0 if phase < duty else -1.0
    s = math.sin(2.0 * math.pi * freq * t)
    s += 0.35 * math.sin(2.0 * math.pi * freq * 2 * t)
    s += 0.15 * math.sin(2.0 * math.pi * freq * 3 * t)
    return s if phase < 0.5 else -s * 0.85


def _note_wave(freq, duration, wave="sine", volume=0.16, duty=0.45, attack=0.12, release=0.42):
    count = max(1, int(SAMPLE_RATE * duration))
    # Limite attack/release pour éviter les « blancs » sur notes courtes
    attack = min(max(0.01, attack), 0.18)
    release = min(max(0.02, release), 0.22)
    attack_n = max(1, int(count * attack))
    release_n = max(1, int(count * release))
    if attack_n + release_n > count:
        attack_n = max(1, count // 8)
        release_n = max(1, min(count // 5, count - attack_n))
    sustain_end = count - release_n
    amp = volume * 32767.0
    samples = [0] * count
    phase = 0.0
    inc = freq / SAMPLE_RATE
    phase2 = 0.0
    inc2 = inc * 2.0
    inc3 = inc * 3.0
    phase3 = 0.0
    det_inc = inc * 1.003
    det_ph = 0.0
    for i in range(count):
        if (i & 2047) == 0:
            time.sleep(0)
        if i < attack_n:
            x = i / attack_n
            env = x * x * (3.0 - 2.0 * x)
        elif i > sustain_end:
            x = (count - i) / release_n
            env = 0.35 + 0.65 * (x * x)  # ne tombe pas à zéro trop tôt
        else:
            env = 1.0
        s0 = _SINE[int(phase * _SINE_N) & _SINE_MASK]
        s2 = _SINE[int(phase2 * _SINE_N) & _SINE_MASK]
        s3 = _SINE[int(phase3 * _SINE_N) & _SINE_MASK]
        if wave == "triangle":
            s = 4.0 * abs(phase - 0.5) - 1.0
        elif wave in ("saw", "pulse", "square"):
            s = 1.0 if phase < duty else -1.0
            s = s * 0.85 + 0.15 * s0
        elif wave == "supersaw":
            sd = _SINE[int(det_ph * _SINE_N) & _SINE_MASK]
            s = s0 + 0.30 * s2 + 0.12 * s3 + 0.22 * sd
            det_ph += det_inc
            if det_ph >= 1.0:
                det_ph -= 1.0
        else:
            s = s0 + 0.18 * s2
        phase += inc
        phase2 += inc2
        phase3 += inc3
        if phase >= 1.0:
            phase -= 1.0
        if phase2 >= 1.0:
            phase2 -= 1.0
        if phase3 >= 1.0:
            phase3 -= 1.0
        samples[i] = int(amp * env * s)
    return samples


def _silence(duration):
    return [0] * max(1, int(SAMPLE_RATE * duration))


def _mix_buffer(buffer, offset, chunk, gain=1.0):
    """Additionne sans clipper : la saturation se règle à la fin (_finalize_audio)."""
    end = offset + len(chunk)
    if end > len(buffer):
        buffer.extend([0] * (end - len(buffer)))
    if gain == 1.0:
        for i, sample in enumerate(chunk):
            buffer[offset + i] += sample
        return
    for i, sample in enumerate(chunk):
        buffer[offset + i] += int(sample * gain)


def _sequence_to_buffer(
    sequence,
    default_wave="sine",
    default_vol=0.14,
    default_duty=0.45,
    attack=0.12,
    release=0.42,
    legato=False,
    overlap=0.38,
):
    """Si legato=True, les notes se chevauchent (phrasé lié, sans coupure)."""
    buffer = []
    pos = 0
    for item in sequence:
        if item[0] == ".":
            name, duration = ".", item[1]
            wave, vol, duty = default_wave, default_vol, default_duty
        elif len(item) == 2:
            name, duration = item
            wave, vol, duty = default_wave, default_vol, default_duty
        elif len(item) == 3:
            name, duration, wave = item
            vol, duty = default_vol, default_duty
        elif len(item) == 4:
            name, duration, wave, vol = item
            duty = default_duty
        else:
            name, duration, wave, vol, duty = item
        if name == ".":
            # Silence explicite réduit (évite les longs trous)
            chunk = _silence(min(duration, 0.04))
            _mix_buffer(buffer, pos, chunk)
            pos += max(1, int(SAMPLE_RATE * duration))
            continue
        # Chevauchement par défaut pour combler les blancs entre notes
        sound_dur = duration * (1.0 + (overlap if legato else max(overlap, 0.28)))
        chunk = _note_wave(
            NOTE[name], sound_dur, wave=wave, volume=vol, duty=duty,
            attack=attack, release=release,
        )
        _mix_buffer(buffer, pos, chunk)
        pos += max(1, int(SAMPLE_RATE * duration))
    return buffer


def _arp_chord(notes, duration, step=0.08, wave="triangle", vol=0.07):
    seq = []
    t = 0.0
    idx = 0
    while t < duration - 0.001:
        d = min(step, duration - t)
        seq.append((notes[idx % len(notes)], d, wave, vol))
        t += d
        idx += 1
    return seq


def _chord_pad(notes, duration, wave="sine", vol=0.04, attack=0.28, release=0.40):
    """Accord tenu (pad trance), notes simultanées et liées."""
    buffer = []
    for name in notes:
        chunk = _note_wave(
            NOTE[name], duration, wave=wave, volume=vol,
            attack=attack, release=release,
        )
        _mix_buffer(buffer, 0, chunk)
    return buffer


def _kick(duration=0.08, vol=0.18):
    count = max(1, int(SAMPLE_RATE * duration))
    samples = [0] * count
    for i in range(count):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 38)
        freq = 70 + 140 * math.exp(-t * 28)
        phase = freq * t
        s = _SINE[int((phase % 1.0) * _SINE_N) & _SINE_MASK]
        samples[i] = int(vol * env * s * 32767)
    return samples


def _hihat(duration=0.04, vol=0.028):
    """Tick aigu en sinus (pas de bruit blanc)."""
    count = max(1, int(SAMPLE_RATE * duration))
    samples = [0] * count
    inc = 6200.0 / SAMPLE_RATE
    phase = 0.0
    for i in range(count):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 140)
        s = _SINE[int(phase * _SINE_N) & _SINE_MASK]
        phase += inc
        if phase >= 1.0:
            phase -= 1.0
        samples[i] = int(s * vol * env * 32767)
    return samples


def _clap(duration=0.14, vol=0.05):
    """Clap tonal, sans grain aléatoire."""
    count = max(1, int(SAMPLE_RATE * duration))
    samples = [0] * count
    inc = 1800.0 / SAMPLE_RATE
    inc2 = 2400.0 / SAMPLE_RATE
    p1 = 0.0
    p2 = 0.0
    for i in range(count):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 28)
        if 0.011 < t < 0.018:
            env *= 0.35
        s = _SINE[int(p1 * _SINE_N) & _SINE_MASK]
        s += 0.45 * _SINE[int(p2 * _SINE_N) & _SINE_MASK]
        p1 += inc
        p2 += inc2
        if p1 >= 1.0:
            p1 -= 1.0
        if p2 >= 1.0:
            p2 -= 1.0
        samples[i] = int(s * vol * env * 32767)
    return samples


def _add_drums(buffer, pattern, step=0.12, loops=1):
    """pattern: liste de ('k'|'h'|'c'|combo, mult) par pas. Combo: 'kh', 'kc'…"""
    pos = 0
    for _ in range(loops):
        for kind, mult in pattern:
            dur = step * mult
            if "k" in kind:
                _mix_buffer(buffer, pos, _kick(min(0.10, dur * 0.75)))
            if "c" in kind:
                _mix_buffer(buffer, pos, _clap(max(0.10, dur * 0.85)))
            if "h" in kind:
                _mix_buffer(buffer, pos, _hihat(dur * 0.45))
            pos += int(SAMPLE_RATE * dur)


def _rush_drums(bars=2, beat=0.36):
    """Groove neuf rushwave-v2 — kick décalé, clap tardif."""
    step = beat / 2.0
    bar = [
        ("k", 1), ("h", 1), ("h", 1), ("h", 1),
        ("kc", 1), ("h", 1), ("k", 1), ("h", 1),
    ]
    return bar * bars, step


# ——— rushwave-v2 : compositions neuves, synthèse locale uniquement ———

BEAT = 0.36  # ~167 BPM


def _build_title_track():
    """Titre — motif E-G-B-A puis chute F-D (créé pour OrbeRush)."""
    lead = [
        ("E5", BEAT, "triangle", 0.10), ("G5", BEAT / 2, "square", 0.09),
        ("B5", BEAT / 2, "triangle", 0.10), ("A5", BEAT, "square", 0.09),
        ("F5", BEAT, "triangle", 0.09), ("D5", BEAT * 2, "sine", 0.10),
        ("G5", BEAT / 2, "square", 0.09), ("E5", BEAT / 2, "triangle", 0.09),
        ("B4", BEAT, "square", 0.08), ("D5", BEAT, "triangle", 0.09),
        ("E5", BEAT * 2, "sine", 0.10), ("G4", BEAT * 2, "triangle", 0.08),
    ]
    bass = [
        ("E2", BEAT * 2, "saw", 0.10), ("B2", BEAT * 2, "saw", 0.09),
        ("G2", BEAT * 2, "saw", 0.09), ("D3", BEAT * 2, "saw", 0.09),
        ("E2", BEAT * 2, "saw", 0.10), ("A2", BEAT * 2, "saw", 0.09),
        ("B2", BEAT * 2, "saw", 0.09), ("E2", BEAT * 2, "saw", 0.08),
    ]
    pad = _chord_pad(["E3", "G3", "B3"], BEAT * 16, "sine", 0.034, 0.10, 0.14)
    drums, step = _rush_drums(2, BEAT)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.03, release=0.11, legato=True, overlap=0.40),
            _sequence_to_buffer(lead, attack=0.02, release=0.09, legato=True, overlap=0.42),
            drums=drums, drum_step=step, drum_loops=1,
        ),
        loop_len,
    )


def _build_menu_track():
    """Menus — ostinato B-D-F-E (mode mineur)."""
    lead = [
        ("B4", BEAT, "square", 0.09), ("D5", BEAT, "triangle", 0.09),
        ("F5", BEAT, "square", 0.09), ("E5", BEAT * 2, "triangle", 0.10),
        ("D5", BEAT, "square", 0.08), ("B4", BEAT, "triangle", 0.08),
        ("G4", BEAT * 2, "sine", 0.09),
        ("A4", BEAT, "square", 0.08), ("B4", BEAT, "triangle", 0.09),
        ("D5", BEAT * 2, "square", 0.09), ("F5", BEAT * 2, "triangle", 0.08),
    ]
    bass = [
        ("B2", BEAT * 2, "saw", 0.10), ("F2", BEAT * 2, "saw", 0.09),
        ("G2", BEAT * 2, "saw", 0.09), ("D3", BEAT * 2, "saw", 0.09),
        ("E2", BEAT * 2, "saw", 0.09), ("B2", BEAT * 2, "saw", 0.10),
        ("A2", BEAT * 2, "saw", 0.09), ("F2", BEAT * 2, "saw", 0.08),
    ]
    pad = _chord_pad(["B3", "D4", "F4"], BEAT * 16, "sine", 0.032, 0.10, 0.14)
    drums, step = _rush_drums(2, BEAT)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.03, release=0.11, legato=True, overlap=0.40),
            _sequence_to_buffer(lead, attack=0.02, release=0.09, legato=True, overlap=0.44),
            drums=drums, drum_step=step, drum_loops=1,
        ),
        loop_len,
    )


def _build_hub_track():
    """Hub — nappe lente G-B-D-E."""
    lead = [
        ("G4", BEAT * 2, "sine", 0.08), ("B4", BEAT * 2, "triangle", 0.08),
        ("D5", BEAT * 2, "sine", 0.09), ("E5", BEAT * 2, "triangle", 0.08),
        ("B4", BEAT * 2, "sine", 0.08), ("A4", BEAT * 2, "triangle", 0.07),
        ("G4", BEAT * 2, "sine", 0.08), ("E4", BEAT * 2, "triangle", 0.07),
    ]
    bass = [
        ("G2", BEAT * 4, "sine", 0.08), ("D3", BEAT * 4, "sine", 0.07),
        ("E2", BEAT * 4, "sine", 0.07), ("B2", BEAT * 4, "sine", 0.07),
    ]
    pad = _chord_pad(["G3", "B3", "D4"], BEAT * 16, "sine", 0.030, 0.12, 0.16)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.04, release=0.14, legato=True, overlap=0.38),
            _sequence_to_buffer(lead, attack=0.04, release=0.12, legato=True, overlap=0.40),
        ),
        loop_len,
    )


def _build_game_track():
    """Partie — pulse E-B-G syncopé (identité rushwave)."""
    lead = [
        ("E5", BEAT / 2, "square", 0.09), ("B4", BEAT / 2, "square", 0.08),
        ("G5", BEAT, "triangle", 0.10), ("F5", BEAT / 2, "square", 0.09),
        ("E5", BEAT / 2, "triangle", 0.09), ("D5", BEAT, "square", 0.08),
        ("B5", BEAT / 2, "triangle", 0.10), ("A5", BEAT / 2, "square", 0.09),
        ("G5", BEAT, "triangle", 0.09), ("E5", BEAT, "square", 0.08),
        ("B4", BEAT / 2, "square", 0.08), ("D5", BEAT / 2, "triangle", 0.09),
        ("E5", BEAT * 2, "sine", 0.10),
    ]
    bass = [
        ("E2", BEAT, "saw", 0.11), ("B2", BEAT, "saw", 0.09),
        ("G2", BEAT, "saw", 0.10), ("D3", BEAT, "saw", 0.09),
        ("A2", BEAT, "saw", 0.10), ("E2", BEAT, "saw", 0.11),
        ("B2", BEAT, "saw", 0.09), ("G2", BEAT, "saw", 0.09),
    ]
    pad = _chord_pad(["E3", "G3", "B3"], BEAT * 16, "triangle", 0.032, 0.08, 0.12)
    drums, step = _rush_drums(2, BEAT)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.02, release=0.09, legato=True, overlap=0.46),
            _sequence_to_buffer(lead, attack=0.015, release=0.08, legato=True, overlap=0.48),
            drums=drums, drum_step=step, drum_loops=1,
        ),
        loop_len,
    )


def _build_adventure_track():
    """Aventure — exploration D-F-A-G."""
    lead = [
        ("D5", BEAT, "triangle", 0.09), ("F5", BEAT, "square", 0.09),
        ("A5", BEAT * 2, "triangle", 0.10), ("G5", BEAT, "square", 0.09),
        ("F5", BEAT, "triangle", 0.08), ("E5", BEAT * 2, "sine", 0.09),
        ("D5", BEAT, "triangle", 0.08), ("A4", BEAT, "square", 0.08),
        ("C5", BEAT * 2, "triangle", 0.09), ("D5", BEAT * 2, "sine", 0.09),
    ]
    bass = [
        ("D2", BEAT * 2, "saw", 0.10), ("A2", BEAT * 2, "saw", 0.09),
        ("F2", BEAT * 2, "saw", 0.09), ("C3", BEAT * 2, "saw", 0.09),
        ("G2", BEAT * 2, "saw", 0.09), ("D3", BEAT * 2, "saw", 0.09),
        ("A2", BEAT * 2, "saw", 0.09), ("D2", BEAT * 2, "saw", 0.08),
    ]
    pad = _chord_pad(["D3", "F3", "A3"], BEAT * 16, "sine", 0.030, 0.10, 0.14)
    drums, step = _rush_drums(2, BEAT)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.03, release=0.11, legato=True, overlap=0.40),
            _sequence_to_buffer(lead, attack=0.02, release=0.10, legato=True, overlap=0.42),
            drums=drums, drum_step=step, drum_loops=1,
        ),
        loop_len,
    )


def _build_shop_track():
    """Boutique — sauts G-E-B-A."""
    lead = [
        ("G4", BEAT, "triangle", 0.08), ("E5", BEAT, "triangle", 0.09),
        ("B4", BEAT, "square", 0.08), ("A4", BEAT * 2, "sine", 0.09),
        ("D5", BEAT, "square", 0.08), ("B5", BEAT, "triangle", 0.09),
        ("A5", BEAT, "square", 0.08), ("G5", BEAT * 2, "triangle", 0.09),
        ("E5", BEAT, "square", 0.08), ("D5", BEAT, "triangle", 0.08),
        ("B4", BEAT * 2, "sine", 0.08),
    ]
    bass = [
        ("G2", BEAT * 2, "sine", 0.08), ("D3", BEAT * 2, "sine", 0.07),
        ("E2", BEAT * 2, "sine", 0.07), ("B2", BEAT * 2, "sine", 0.07),
        ("A2", BEAT * 2, "sine", 0.07), ("G2", BEAT * 2, "sine", 0.08),
    ]
    pad = _chord_pad(["G3", "B3", "D4", "E4"], BEAT * 16, "sine", 0.028, 0.12, 0.16)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.04, release=0.12, legato=True, overlap=0.40),
            _sequence_to_buffer(lead, attack=0.03, release=0.10, legato=True, overlap=0.42),
        ),
        loop_len,
    )


def _build_boutique_track():
    """Marché — étincelles E-G-B-D."""
    lead = [
        ("E5", BEAT, "square", 0.08), ("G5", BEAT, "triangle", 0.09),
        ("B5", BEAT, "triangle", 0.09), ("G5", BEAT, "square", 0.08),
        ("A5", BEAT, "triangle", 0.08), ("E5", BEAT * 2, "sine", 0.08),
        ("D5", BEAT, "square", 0.08), ("E5", BEAT * 2, "triangle", 0.09),
    ]
    pad = _chord_pad(["E3", "G3", "B3"], BEAT * 16, "sine", 0.030, 0.10, 0.14)
    sparkle = _arp_chord(["E5", "G5", "B5", "D6"], BEAT * 8, BEAT / 2, "triangle", 0.028)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(sparkle, attack=0.02, release=0.08, legato=True, overlap=0.35),
            _sequence_to_buffer(lead, attack=0.02, release=0.09, legato=True, overlap=0.44),
        ),
        loop_len,
    )


def _build_pass_track():
    """Passe — thème B-D-F-A (pas de fanfare majeure)."""
    lead = [
        ("B4", BEAT, "square", 0.09), ("D5", BEAT, "square", 0.09),
        ("F5", BEAT, "triangle", 0.10), ("A5", BEAT * 2, "triangle", 0.11),
        ("G5", BEAT, "square", 0.09), ("F5", BEAT, "square", 0.09),
        ("D5", BEAT * 2, "triangle", 0.09),
        ("E5", BEAT, "square", 0.08), ("B4", BEAT * 2, "sine", 0.10),
    ]
    bass = [
        ("B2", BEAT * 2, "saw", 0.10), ("F2", BEAT * 2, "saw", 0.09),
        ("G2", BEAT * 2, "saw", 0.09), ("D3", BEAT * 2, "saw", 0.09),
        ("A2", BEAT * 2, "saw", 0.09), ("E2", BEAT * 2, "saw", 0.09),
        ("F2", BEAT * 2, "saw", 0.09), ("B2", BEAT * 2, "saw", 0.08),
    ]
    pad = _chord_pad(["B3", "D4", "F4"], BEAT * 16, "sine", 0.030, 0.10, 0.14)
    drums, step = _rush_drums(2, BEAT)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.03, release=0.11, legato=True, overlap=0.40),
            _sequence_to_buffer(lead, attack=0.02, release=0.10, legato=True, overlap=0.42),
            drums=drums, drum_step=step, drum_loops=1,
        ),
        loop_len,
    )


def _build_creative_track():
    """Éditeur — boucle A-E-B ouverte."""
    lead = [
        ("A4", BEAT * 2, "sine", 0.07), ("E5", BEAT * 2, "triangle", 0.08),
        ("B4", BEAT * 2, "sine", 0.07), ("F5", BEAT * 2, "triangle", 0.08),
        ("G4", BEAT * 2, "sine", 0.07), ("D5", BEAT * 3, "triangle", 0.08),
    ]
    bass = [
        ("A2", BEAT * 4, "sine", 0.07), ("E2", BEAT * 4, "sine", 0.06),
        ("B2", BEAT * 4, "sine", 0.06), ("A2", BEAT * 4, "sine", 0.07),
    ]
    pad = _chord_pad(["A3", "E4", "B4"], BEAT * 16, "sine", 0.028, 0.14, 0.18)
    loop_len = BEAT * 16
    return _loop_pad(
        _compose(
            pad,
            _sequence_to_buffer(bass, attack=0.05, release=0.16, legato=True, overlap=0.38),
            _sequence_to_buffer(lead, attack=0.05, release=0.14, legato=True, overlap=0.40),
        ),
        loop_len,
    )


def _compose(*layers, drums=None, drum_step=0.12, drum_loops=1):
    max_len = max(len(layer) for layer in layers)
    buffer = [0] * max_len
    for layer in layers:
        _mix_buffer(buffer, 0, layer[:max_len] if len(layer) < max_len else layer)
    if drums:
        _add_drums(buffer, drums, step=drum_step, loops=drum_loops)
    return _finalize_audio(buffer)


def _loop_pad(buffer, target_sec, fade=0.08):
    """Étend ou coupe pour une boucle de durée fixe, avec fondu aux jointures."""
    target = int(SAMPLE_RATE * target_sec)
    if len(buffer) >= target:
        out = buffer[:target]
    else:
        out = buffer[:]
        while len(out) < target:
            remain = target - len(out)
            out.extend(buffer[: min(len(buffer), remain)])
        out = out[:target]
    fade_n = min(int(SAMPLE_RATE * fade), max(1, len(out) // 6))
    if fade_n > 2:
        for i in range(fade_n):
            x = i / fade_n
            a = x * x * (3.0 - 2.0 * x)
            head = out[i]
            tail = out[len(out) - fade_n + i]
            out[i] = int(head * a + tail * (1.0 - a))
    return _finalize_audio(out)


def _build_victory_jingle():
    """Victoire — E-G-B-E (motif rushwave)."""
    notes = [
        ("E5", 0.10, "square", 0.13), ("G5", 0.10, "triangle", 0.13),
        ("B5", 0.12, "square", 0.14), ("E6", 0.36, "triangle", 0.15),
    ]
    pad = _chord_pad(["E4", "G4", "B4"], 0.85, "sine", 0.03, 0.08, 0.20)
    return _compose(
        pad,
        _sequence_to_buffer(notes, attack=0.02, release=0.10, legato=True, overlap=0.35),
    )


def _build_defeat_jingle():
    notes = [
        ("B4", 0.13, "square", 0.11), ("G4", 0.13, "triangle", 0.10),
        ("E4", 0.15, "square", 0.09), ("B3", 0.36, "sine", 0.10),
    ]
    pad = _chord_pad(["E3", "G3", "B3"], 0.95, "sine", 0.025, 0.10, 0.28)
    return _compose(
        pad,
        _sequence_to_buffer(notes, attack=0.02, release=0.10, legato=True, overlap=0.35),
    )


def _build_success_jingle():
    """Trophée — B-D-E-G."""
    notes = [
        ("B4", 0.08, "square", 0.13), ("D5", 0.08, "triangle", 0.13),
        ("E5", 0.10, "square", 0.14), ("G5", 0.28, "triangle", 0.15),
    ]
    pad = _chord_pad(["E4", "G4", "B4"], 0.55, "sine", 0.025, 0.06, 0.20)
    return _compose(
        pad,
        _sequence_to_buffer(notes, attack=0.015, release=0.08, legato=True, overlap=0.40),
    )


def _build_death_jingle():
    """Perte de vie — G-E-D-B."""
    notes = [
        ("G5", 0.08, "square", 0.12), ("E5", 0.10, "triangle", 0.11),
        ("D5", 0.12, "square", 0.10), ("B4", 0.28, "sine", 0.11),
    ]
    pad = _chord_pad(["E3", "B3"], 0.60, "sine", 0.025, 0.06, 0.22)
    return _compose(
        pad,
        _sequence_to_buffer(notes, attack=0.02, release=0.10, legato=True, overlap=0.35),
    )


TRACK_BUILDERS = {
    "title": _build_title_track,
    "menu": _build_menu_track,
    "hub": _build_hub_track,
    "game": _build_game_track,
    "adventure": _build_adventure_track,
    "shop": _build_shop_track,
    "boutique": _build_boutique_track,
    "pass": _build_pass_track,
    "creative": _build_creative_track,
    "victory": _build_victory_jingle,
    "defeat": _build_defeat_jingle,
    "success": _build_success_jingle,
    "death": _build_death_jingle,
}


def _upsample_2x(samples):
    """22050 → 44100 par interpolation linéaire (évite le resample craquant de pygame)."""
    if len(samples) < 2:
        return samples
    out = [0] * (len(samples) * 2 - 1)
    for i in range(len(samples) - 1):
        a = samples[i]
        b = samples[i + 1]
        out[i * 2] = a
        out[i * 2 + 1] = (a + b) // 2
    out[-1] = samples[-1]
    return out


def _samples_to_wav_bytes(samples):
    mono = [_clamp(s) for s in samples]
    mono = _upsample_2x(mono)
    pcm = array.array("h")
    for s in mono:
        pcm.append(s)
        pcm.append(s)
    data = pcm.tobytes()
    rate = SAMPLE_RATE * 2
    nch = 2
    block = 4
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(data), b"WAVE", b"fmt ", 16, 1, nch,
        rate, rate * block, block, 16, b"data", len(data),
    )
    return header + data


def _cache_path(track):
    return os.path.join(_CACHE_DIR, f"{CACHE_VERSION}_{track}.wav")


def _load_disk_cache(track):
    path = _cache_path(track)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "rb") as f:
            data = f.read()
        if len(data) > 44:
            return data
    except OSError:
        return None
    return None


def _save_disk_cache(track, data):
    try:
        os.makedirs(_CACHE_DIR, exist_ok=True)
        with open(_cache_path(track), "wb") as f:
            f.write(data)
    except OSError:
        pass


def peek_track_wav(track):
    """Retourne les octets WAV si déjà en mémoire ou sur disque, sinon None (jamais de génération)."""
    with _CACHE_LOCK:
        cached = _WAV_CACHE.get(track)
    if cached is not None:
        return cached
    data = _load_disk_cache(track)
    if data is not None:
        with _CACHE_LOCK:
            _WAV_CACHE[track] = data
        return data
    return None


def get_track_wav_bytes(track):
    data = peek_track_wav(track)
    if data is not None:
        return data
    builder = TRACK_BUILDERS.get(track, _build_menu_track)
    data = _samples_to_wav_bytes(builder())
    with _CACHE_LOCK:
        _WAV_CACHE[track] = data
    _save_disk_cache(track, data)
    return data


def _music_worker():
    while True:
        with _WORKER_COND:
            while not _WORKER_QUEUE:
                _WORKER_COND.wait()
            track = _WORKER_QUEUE.pop(0)
        try:
            get_track_wav_bytes(track)
        except Exception:
            pass
        finally:
            with _CACHE_LOCK:
                _IN_FLIGHT.discard(track)


def _ensure_worker():
    global _WORKER_STARTED
    if _WORKER_STARTED:
        return
    _WORKER_STARTED = True
    threading.Thread(target=_music_worker, daemon=True).start()


def request_track_async(track):
    """Demande la génération / le chargement d'une piste sans bloquer."""
    if peek_track_wav(track) is not None:
        return
    _ensure_worker()
    with _CACHE_LOCK:
        if track in _WAV_CACHE or track in _IN_FLIGHT:
            return
        _IN_FLIGHT.add(track)
    with _WORKER_COND:
        if track not in _WORKER_QUEUE:
            _WORKER_QUEUE.append(track)
            _WORKER_COND.notify()


def preload_tracks(*tracks):
    """Pré-génère les pistes (évite un freeze à la sélection de compte / menu)."""
    for track in tracks:
        get_track_wav_bytes(track)


ALL_TRACKS = (
    "title", "menu", "hub", "shop", "boutique", "pass",
    "creative", "game", "adventure", "victory", "defeat", "success", "death",
)

JINGLE_TRACKS = frozenset({"victory", "defeat", "success", "death"})

TRACK_LABELS = {
    "title": "Titre",
    "menu": "Menu",
    "hub": "Hub",
    "shop": "Magasin",
    "boutique": "Boutique",
    "pass": "Passe",
    "creative": "Créatif",
    "game": "Partie",
    "adventure": "Aventure",
    "victory": "Victoire",
    "defeat": "Défaite",
    "success": "Succès",
    "death": "Mort",
}


def preload_tracks_async(*tracks):
    """Pré-génère les pistes en arrière-plan (ne bloque pas l'interface)."""
    if not tracks:
        tracks = ALL_TRACKS
    for track in tracks:
        request_track_async(track)


def _get_sound(track):
    if track not in _SOUND_CACHE:
        wav = get_track_wav_bytes(track)
        _SOUND_CACHE[track] = pygame.mixer.Sound(file=io.BytesIO(wav))
    return _SOUND_CACHE[track]


class MusicManager:
    """Musiques de fond + jingles."""

    FILE_CANDIDATES = {
        "title": ["music_title.ogg", "music_title.mp3", "music_title.wav"],
        "menu": ["music_menu.ogg", "music_menu.mp3", "music_menu.wav"],
        "hub": ["music_hub.ogg", "music_hub.mp3", "music_hub.wav"],
        "game": ["music_game.ogg", "music_game.mp3", "music_game.wav",
                 "orberush_music.mp3", "orberush_music.ogg", "orberush_music.wav"],
        "adventure": ["music_adventure.ogg", "music_adventure.mp3", "music_adventure.wav"],
        "shop": ["music_shop.ogg", "music_shop.mp3", "music_shop.wav"],
        "boutique": ["music_boutique.ogg", "music_boutique.mp3", "music_boutique.wav"],
        "pass": ["music_pass.ogg", "music_pass.mp3", "music_pass.wav"],
        "creative": ["music_creative.ogg", "music_creative.mp3", "music_creative.wav"],
    }

    def __init__(self, volume=0.48):
        self._current = None
        self._volume = volume
        self._jingle_playing = False
        self._last_won = False
        self._last_game_over = False
        self._wav_bio = None
        try:
            pygame.mixer.music.set_volume(volume)
        except pygame.error:
            pass

    @property
    def current_track(self):
        return self._current

    def is_playing(self):
        try:
            return pygame.mixer.music.get_busy()
        except pygame.error:
            return False

    def set_volume(self, volume):
        self._volume = max(0.0, min(1.0, volume))
        try:
            pygame.mixer.music.set_volume(self._volume)
        except pygame.error:
            pass

    def _load_file(self, path):
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(self._volume)
        pygame.mixer.music.play(-1)
        return True

    def _load_generated(self, track):
        wav = peek_track_wav(track)
        if wav is None:
            return False
        bio = io.BytesIO(wav)
        self._wav_bio = bio
        pygame.mixer.music.load(bio, namehint="loop.wav")
        pygame.mixer.music.set_volume(self._volume)
        pygame.mixer.music.play(-1)
        return True

    def play(self, track):
        if track == self._current and not self._jingle_playing:
            return True
        for path in self.FILE_CANDIDATES.get(track, []):
            if os.path.isfile(path):
                try:
                    self._jingle_playing = False
                    self._load_file(path)
                    self._current = track
                    return True
                except pygame.error:
                    continue
        wav = peek_track_wav(track)
        if wav is None:
            request_track_async(track)
            return False
        try:
            self._jingle_playing = False
            bio = io.BytesIO(wav)
            self._wav_bio = bio
            pygame.mixer.music.load(bio, namehint="loop.wav")
            pygame.mixer.music.set_volume(self._volume)
            pygame.mixer.music.play(-1)
            self._current = track
            return True
        except pygame.error:
            self._current = None
            return False

    def play_jingle(self, track):
        """Jingle court (victoire / défaite / succès), une seule fois (coupe la musique)."""
        wav = peek_track_wav(track)
        if wav is None:
            request_track_async(track)
            return False
        self.stop()
        try:
            sound = pygame.mixer.Sound(file=io.BytesIO(wav))
            _SOUND_CACHE[track] = sound
            sound.set_volume(self._volume)
            sound.play()
            self._current = track
            self._jingle_playing = True
            return True
        except pygame.error:
            self._current = None
            self._jingle_playing = False
            return False

    def play_sfx(self, track, volume=None):
        """Effet court sans couper la musique de fond (ex. succès)."""
        try:
            if peek_track_wav(track) is None:
                get_track_wav_bytes(track)
            sound = _get_sound(track)
            vol = self._volume if volume is None else max(0.0, min(1.0, float(volume)))
            sound.set_volume(vol * 0.9)
            sound.play()
            return True
        except (pygame.error, ValueError, TypeError, KeyError):
            return False

    def stop(self):
        try:
            if self.is_playing():
                pygame.mixer.music.stop()
        except pygame.error:
            pass
        self._current = None
        self._jingle_playing = False


SILENT_STATES = frozenset()

SHOP_STATES = frozenset({
    "shop", "shop_gadget", "shop_pouvoir", "shop_objet", "shop_capacite",
})

HUB_STATES = frozenset({
    "inventaire", "poche", "vente", "difficulty", "tutorial_menu",
    "daily_reward_menu", "streak_menu", "settings_menu",
    "ranked_menu", "ranked_result_menu", "ranked_arena",
    "play_mode_menu",
    "local_concours_search",
    "skill_tree_menu", "survie_skill_tree_menu", "equipement_skill_tree_menu",
})

PASS_STATES = frozenset({
    "passe_menu", "passe_plus_menu", "star_upgrade_menu",
})

CREATIVE_STATES = frozenset({
    "creative_menu", "creative_editor", "sprite_page", "sprite_detail_page",
    "world_stats_page", "player_stats_page", "ghost_movement_page", "ghost_path_page",
    "creative_save_name", "creative_partie_page",
})

STATE_TRACK = {
    "start_menu": "title",
    "customization_menu": "title",
    "font_menu": "title",
    "avatar_menu": "title",
    "name_menu": "title",
    "menu": "menu",
    "boutique": "boutique",
}


def sync_music(music, current_state, game_over=False, won=False, is_adventure_mode=False, is_ranked_arena=False):
    """Adapte la musique à l'écran (appelé chaque frame)."""
    if current_state == "music_listener_menu":
        return
    if current_state == "ranked_arena" or is_ranked_arena:
        music.play("game")
        music._last_won = False
        music._last_game_over = False
        return
    if current_state == "local_concours_game":
        music.play("game")
        music._last_won = False
        music._last_game_over = False
        return
    if current_state == "game":
        if won and not music._last_won:
            music.play_jingle("victory")
            music._last_won = True
            return
        if game_over and not music._last_game_over:
            music.play_jingle("defeat")
            music._last_game_over = True
            return
        if won or game_over:
            return
        music.play("game")
        music._last_won = False
        music._last_game_over = False
        return

    music._last_won = False
    music._last_game_over = False

    if current_state in SILENT_STATES:
        music.stop()
    elif current_state in SHOP_STATES:
        music.play("shop")
    elif current_state == "boutique":
        music.play("boutique")
    elif current_state in PASS_STATES:
        music.play("pass")
    elif current_state in CREATIVE_STATES:
        music.play("creative")
    elif current_state in HUB_STATES:
        music.play("hub")
    elif current_state == "menu":
        music.play("menu")
    elif current_state == "start_menu":
        music.play("title")
    elif current_state in STATE_TRACK:
        music.play(STATE_TRACK[current_state])
