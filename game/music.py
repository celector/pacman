"""Musiques Pacman 100% générées (moteur synthé stéréo 44.1 kHz studio, aucune piste externe)."""
import io
import math
import os
import struct
import sys
import threading
import time

import pygame

# Navigateur / wasm : pas de threads natifs
_WEB_RUNTIME = sys.platform in ("emscripten", "wasi")

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    np = None
    _HAS_NUMPY = False

from game.sfx import get_sfx_manager

SAMPLE_RATE = 44100
CACHE_VERSION = "rushwave-v4"
_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CACHE_DIR = os.path.join(_ROOT_DIR, ".music_cache")

# ——— Table chromatique complète (C1 → C7) ———
_SEMITONES = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4,
    "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8,
    "A": 9, "A#": 10, "Bb": 10, "B": 11,
}
NOTE = {}
for _oct in range(1, 8):
    for _name, _semi in _SEMITONES.items():
        _midi = (_oct + 1) * 12 + _semi
        NOTE[f"{_name}{_oct}"] = 440.0 * (2.0 ** ((_midi - 69) / 12.0))


_WAV_CACHE = {}
_SOUND_CACHE = {}
_CACHE_LOCK = threading.Lock()
_IN_FLIGHT = set()
_WORKER_QUEUE = []
_WORKER_COND = threading.Condition()
_WORKER_STARTED = False


# ——— Utilitaires DSP stéréo vectorisés (NumPy) ———

def _pan_gains(pan):
    angle = (max(-1.0, min(1.0, float(pan))) + 1.0) * (math.pi * 0.25)
    return math.cos(angle), math.sin(angle)


def _adsr_env(n, sr, attack=0.012, decay=0.12, sustain=0.72, release=0.08):
    """Enveloppe ADSR lissée (sans clic)."""
    if n <= 1:
        return np.ones(max(1, n), dtype=np.float64)
    a_n = max(1, min(n // 2, int(sr * attack)))
    r_n = max(1, min(n - a_n, int(sr * release)))
    body_n = max(0, n - a_n - r_n)
    d_n = min(body_n, max(1, int(sr * decay)))
    s_n = max(0, body_n - d_n)

    parts = []
    # Courbe d'attaque smoothstep
    ax = np.linspace(0.0, 1.0, a_n, endpoint=False)
    parts.append(ax * ax * (3.0 - 2.0 * ax))
    if d_n > 0:
        dx = np.linspace(0.0, 1.0, d_n, endpoint=False)
        parts.append(sustain + (1.0 - sustain) * np.exp(-dx * 4.0))
    if s_n > 0:
        parts.append(np.full(s_n, sustain, dtype=np.float64))
    rx = np.linspace(1.0, 0.0, r_n, endpoint=True)
    end_lvl = sustain if body_n > 0 else 1.0
    parts.append(end_lvl * (rx * rx))
    env = np.concatenate(parts)
    if len(env) < n:
        env = np.pad(env, (0, n - len(env)))
    return env[:n]


def _synth_voice(
    freq,
    duration,
    wave="lead",
    vol=0.18,
    pan=0.0,
    attack=0.012,
    decay=0.14,
    sustain=0.72,
    release=0.10,
    brightness=1.0,
    vibrato=0.0,
):
    """Synthétise une note stéréo sans aliasing par synthèse additive / FM."""
    n = max(2, int(SAMPLE_RATE * duration))
    t = np.arange(n, dtype=np.float32) / np.float32(SAMPLE_RATE)
    nyq = SAMPLE_RATE * 0.44
    two_pi = np.float32(2.0 * math.pi)

    # Vibrato doux qui s'installe progressivement sur les notes tenues
    if vibrato > 0.0 and duration > 0.22:
        vib_ramp = np.clip((t - np.float32(0.09)) / np.float32(0.18), 0.0, 1.0)
        vib = np.float32(1.0) + np.float32(vibrato) * vib_ramp * np.sin(two_pi * np.float32(5.6) * t)
        phase_base = two_pi * np.cumsum(np.float32(freq) * vib, dtype=np.float64).astype(np.float32) / np.float32(SAMPLE_RATE)
    else:
        phase_base = (two_pi * np.float32(freq)) * t

    env = _adsr_env(n, SAMPLE_RATE, attack=attack, decay=decay, sustain=sustain, release=release).astype(np.float32)

    if wave == "supersaw":
        # 5 voix désaccordées réparties en stéréo
        detunes = (-0.0065, -0.0030, 0.0, 0.0032, 0.0068)
        pans = (-0.72, -0.35, 0.0, 0.35, 0.72)
        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        max_k = min(7, max(2, int(nyq / max(freq, 20.0))))
        for det, vp in zip(detunes, pans):
            ph = phase_base * np.float32(1.0 + det)
            v = np.zeros(n, dtype=np.float32)
            for k in range(1, max_k + 1):
                damp = np.exp(-t * np.float32((1.1 + 0.50 * (k - 1)) / max(0.3, brightness)))
                v += np.float32(1.0 / (k ** 1.08)) * damp * np.sin(np.float32(k) * ph)
            gl, gr = _pan_gains(max(-1.0, min(1.0, pan * 0.4 + vp * 0.8)))
            left += v * np.float32(gl)
            right += v * np.float32(gr)
        scale = np.float32((vol / len(detunes)) * 1.55)
        return np.stack((left * env * scale, right * env * scale), axis=-1).astype(np.float64)

    if wave == "pad":
        # Nappe stéréo chaleureuse avec légère dérive L/R
        ph_l = phase_base * np.float32(0.9982)
        ph_r = phase_base * np.float32(1.0018)
        lfo = np.float32(0.82) + np.float32(0.18) * np.sin(two_pi * np.float32(0.45) * t)
        left = (
            np.sin(ph_l)
            + np.float32(0.34) * lfo * np.sin(np.float32(2.0) * ph_l)
            + np.float32(0.16) * lfo * np.sin(np.float32(3.0) * ph_l)
            + np.float32(0.08) * np.sin(np.float32(0.5) * ph_l)
        )
        right = (
            np.sin(ph_r)
            + np.float32(0.34) * lfo * np.sin(np.float32(2.0) * ph_r)
            + np.float32(0.16) * lfo * np.sin(np.float32(3.0) * ph_r)
            + np.float32(0.08) * np.sin(np.float32(0.5) * ph_r)
        )
        gl, gr = _pan_gains(pan)
        return np.stack((left * env * np.float32(vol * gl), right * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "fm_bell":
        # Cloche / célesta FM brillante et cristalline
        mod_env = np.exp(-t * np.float32(5.2 / max(0.35, brightness)))
        mod = np.float32(2.2 * brightness) * mod_env * np.sin(phase_base * np.float32(2.0))
        sig = np.sin(phase_base + mod) + np.float32(0.28) * np.exp(-t * np.float32(7.5)) * np.sin(phase_base * np.float32(3.0))
        gl, gr = _pan_gains(pan)
        return np.stack((sig * env * np.float32(vol * gl), sig * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "rhodes":
        # Piano électrique chaleureux (fondamentale douce + tine légère à l'attaque)
        tine = np.float32(0.38) * np.exp(-t * np.float32(24.0)) * np.sin(phase_base * np.float32(7.0))
        trem = np.float32(0.92) + np.float32(0.08) * np.sin(two_pi * np.float32(4.2) * t)
        sig = (np.sin(phase_base) + np.float32(0.26) * np.sin(np.float32(2.0) * phase_base) + tine) * trem
        gl, gr = _pan_gains(pan)
        return np.stack((sig * env * np.float32(vol * gl), sig * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "pluck":
        # Pluck analogique : harmoniques brillants à l'attaque qui se ferment vite
        max_k = min(9, max(2, int(nyq / max(freq, 20.0))))
        sig = np.zeros(n, dtype=np.float32)
        for k in range(1, max_k + 1):
            filt_decay = np.exp(-t * np.float32((3.4 + 2.8 * (k - 1)) / max(0.3, brightness)))
            sig += np.float32(1.0 / (k ** 1.0)) * filt_decay * np.sin(np.float32(k) * phase_base)
        gl, gr = _pan_gains(pan)
        return np.stack((sig * env * np.float32(vol * gl), sig * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "bass":
        # Basse punchy : sous-basse propre + harmoniques riches
        sub = np.sin(phase_base)
        max_k = min(9, max(2, int(nyq / max(freq, 20.0))))
        harm = np.zeros(n, dtype=np.float32)
        for k in range(2, max_k + 1):
            filt = np.exp(-t * np.float32((2.8 + 1.5 * (k - 1)) / max(0.3, brightness)))
            harm += np.float32(1.0 / (k ** 1.0)) * filt * np.sin(np.float32(k) * phase_base)
        sig = np.float32(0.72) * sub + np.float32(0.68) * harm
        gl, gr = _pan_gains(pan * 0.25)
        return np.stack((sig * env * np.float32(vol * gl), sig * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "sub":
        sig = np.sin(phase_base) + np.float32(0.20) * np.sin(np.float32(2.0) * phase_base) * np.exp(-t * np.float32(3.5))
        gl, gr = _pan_gains(0.0)
        return np.stack((sig * env * np.float32(vol * gl), sig * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    if wave == "chip":
        # Lead arcade moderne (carré band-limited + micro-chorus stéréo)
        ph_l = phase_base * np.float32(0.9990)
        ph_r = phase_base * np.float32(1.0010)
        left = np.zeros(n, dtype=np.float32)
        right = np.zeros(n, dtype=np.float32)
        max_k = min(11, max(3, int(nyq / max(freq, 20.0))))
        for k in range(1, max_k + 1, 2):
            w = np.float32(1.0 / (k ** 1.05))
            damp = np.exp(-t * np.float32(0.75 * (k - 1)))
            left += w * damp * np.sin(np.float32(k) * ph_l)
            right += w * damp * np.sin(np.float32(k) * ph_r)
        gl, gr = _pan_gains(pan)
        return np.stack((left * env * np.float32(vol * gl), right * env * np.float32(vol * gr)), axis=-1).astype(np.float64)

    # "lead" par défaut : synthwave expressif (saw/pulse doux + chorus stéréo)
    ph_l = phase_base * np.float32(0.9985)
    ph_r = phase_base * np.float32(1.0015)
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)
    max_k = min(9, max(3, int(nyq / max(freq, 20.0))))
    for k in range(1, max_k + 1):
        w = np.float32((1.0 / (k ** 1.08)) * (1.0 if k % 2 == 1 else 0.62))
        damp = np.exp(-t * np.float32((0.85 + 0.42 * (k - 1)) / max(0.35, brightness)))
        left += w * damp * np.sin(np.float32(k) * ph_l)
        right += w * damp * np.sin(np.float32(k) * ph_r)
    gl, gr = _pan_gains(pan)
    return np.stack((left * env * np.float32(vol * gl), right * env * np.float32(vol * gr)), axis=-1).astype(np.float64)


def _fft_filter(sig, low_hz=None, high_hz=None):
    n = len(sig)
    if n < 8:
        return sig
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    gain = np.ones_like(freqs)
    if low_hz and low_hz > 0:
        gain *= 1.0 / np.sqrt(1.0 + (low_hz / np.maximum(freqs, 1.0)) ** 4)
    if high_hz and high_hz > 0:
        gain *= 1.0 / np.sqrt(1.0 + (freqs / high_hz) ** 4)
    return np.fft.irfft(spec * gain, n=n)


# ——— Synthèse de batterie studio (Kick, Snare, Clap, Hi-Hats, Shaker, Tom, Crash) ———

def _drum_kick(vol=0.52, punch=1.0):
    dur = 0.24
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    freqs = 46.0 + 135.0 * punch * np.exp(-t * 36.0)
    phase = 2.0 * math.pi * np.cumsum(freqs) / SAMPLE_RATE
    body = np.sin(phase) * np.exp(-t * 11.5)
    # Transitoire d'impact subtil
    click = np.sin(2.0 * math.pi * 2200.0 * t) * np.exp(-t * 240.0) * 0.28 * punch
    sig = np.tanh((body + click) * 1.45) * vol
    return np.stack((sig, sig), axis=-1)


def _drum_snare(rng, vol=0.34):
    dur = 0.20
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    freqs = 122.0 + 82.0 * np.exp(-t * 48.0)
    phase = 2.0 * math.pi * np.cumsum(freqs) / SAMPLE_RATE
    body = np.sin(phase) * np.exp(-t * 24.0) * 0.65
    noise_l = _fft_filter(rng.standard_normal(n), low_hz=1100, high_hz=8500) * np.exp(-t * 19.0) * 0.72
    noise_r = _fft_filter(rng.standard_normal(n), low_hz=1100, high_hz=8500) * np.exp(-t * 19.0) * 0.72
    return np.stack(((body + noise_l) * vol, (body + noise_r) * vol), axis=-1)


def _drum_clap(rng, vol=0.28):
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    nl = _fft_filter(rng.standard_normal(n), low_hz=950, high_hz=6500)
    nr = _fft_filter(rng.standard_normal(n), low_hz=950, high_hz=6500)
    env = np.zeros(n, dtype=np.float64)
    for offset in (0.0, 0.010, 0.020, 0.032):
        m = t >= offset
        dt = t[m] - offset
        decay = 16.0 if offset >= 0.03 else 95.0
        amp = 0.9 if offset >= 0.03 else 0.55
        env[m] += amp * np.exp(-dt * decay)
    return np.stack((nl * env * vol, nr * env * vol), axis=-1)


def _drum_hihat(rng, open_hat=False, vol=0.14, pan=0.18):
    dur = 0.24 if open_hat else 0.055
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    decay = 13.0 if open_hat else 78.0
    noise = _fft_filter(rng.standard_normal(n), low_hz=6800, high_hz=14500)
    # Légère couleur métallique FM
    metal = (
        np.sin(2.0 * math.pi * 7320.0 * t)
        + np.sin(2.0 * math.pi * 9840.0 * t)
    ) * 0.12
    sig = (noise + metal) * np.exp(-t * decay) * vol
    gl, gr = _pan_gains(pan)
    return np.stack((sig * gl, sig * gr), axis=-1)


def _drum_shaker(rng, vol=0.09, pan=-0.22):
    dur = 0.065
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    noise = _fft_filter(rng.standard_normal(n), low_hz=5200, high_hz=12800)
    env = np.sin(math.pi * np.clip(t / dur, 0.0, 1.0)) * np.exp(-t * 28.0)
    gl, gr = _pan_gains(pan)
    return np.stack((noise * env * vol * gl, noise * env * vol * gr), axis=-1)


def _drum_rim(vol=0.18, pan=-0.16):
    dur = 0.05
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    sig = (np.sin(2.0 * math.pi * 520.0 * t) + 0.55 * np.sin(2.0 * math.pi * 1480.0 * t)) * np.exp(-t * 90.0) * vol
    gl, gr = _pan_gains(pan)
    return np.stack((sig * gl, sig * gr), axis=-1)


def _drum_tom(freq=130.0, vol=0.30, pan=0.25):
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    freqs = freq * (0.62 + 0.65 * np.exp(-t * 26.0))
    phase = 2.0 * math.pi * np.cumsum(freqs) / SAMPLE_RATE
    sig = np.sin(phase) * np.exp(-t * 14.0) * vol
    gl, gr = _pan_gains(pan)
    return np.stack((sig * gl, sig * gr), axis=-1)


def _drum_crash(rng, vol=0.16):
    dur = 0.95
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    nl = _fft_filter(rng.standard_normal(n), low_hz=4500, high_hz=14500)
    nr = _fft_filter(rng.standard_normal(n), low_hz=4500, high_hz=14500)
    env = (1.0 - np.exp(-t * 180.0)) * np.exp(-t * 3.2)
    return np.stack((nl * env * vol, nr * env * vol), axis=-1)


# ——— Séquenceur et effets de mixage / mastering ———

class _TrackCanvas:
    """Table de mixage stéréo multi-pistes avec effets, sidechain et boucle parfaite."""

    def __init__(self, loop_sec, tail_sec=2.2, seed=42):
        self.loop_sec = float(loop_sec)
        self.loop_n = int(round(SAMPLE_RATE * self.loop_sec))
        self.tail_n = int(round(SAMPLE_RATE * tail_sec))
        self.total_n = self.loop_n + self.tail_n
        self.rng = np.random.default_rng(seed)

        self.drums = np.zeros((self.total_n, 2), dtype=np.float64)
        self.bass = np.zeros((self.total_n, 2), dtype=np.float64)
        self.pads = np.zeros((self.total_n, 2), dtype=np.float64)
        self.melody = np.zeros((self.total_n, 2), dtype=np.float64)
        self.kick_positions = []

    def _add_to(self, bus, start_sec, chunk):
        start = int(round(SAMPLE_RATE * start_sec))
        if start < 0 or start >= self.total_n:
            return
        end = min(self.total_n, start + chunk.shape[0])
        bus[start:end] += chunk[:end - start]

    def add_note(self, bus_name, start_sec, note_name, dur, wave="lead", vol=0.18, pan=0.0, **kw):
        freq = NOTE.get(note_name)
        if not freq:
            return
        chunk = _synth_voice(freq, dur, wave=wave, vol=vol, pan=pan, **kw)
        bus = getattr(self, bus_name)
        self._add_to(bus, start_sec, chunk)

    def add_chord(self, bus_name, start_sec, notes, dur, wave="pad", vol=0.09, spread=0.65, strum=0.0, **kw):
        k = max(1, len(notes))
        for i, name in enumerate(notes):
            pan = -spread + (2.0 * spread * i / max(1, k - 1)) if k > 1 else 0.0
            self.add_note(bus_name, start_sec + i * strum, name, dur, wave=wave, vol=vol, pan=pan, **kw)

    def add_sequence(self, bus_name, seq, start_sec=0.0, step_unit=1.0, wave="lead", vol=0.18, pan=0.0, gate=1.08, **kw):
        """seq: liste de (note_ou_None, duree_en_unites[, wave[, vol]])."""
        t = start_sec
        for item in seq:
            name = item[0]
            dur_u = item[1]
            w = item[2] if len(item) > 2 else wave
            v = item[3] if len(item) > 3 else vol
            dur_s = dur_u * step_unit
            if name and name != ".":
                self.add_note(bus_name, t, name, dur_s * gate, wave=w, vol=v, pan=pan, **kw)
            t += dur_s

    def add_arp(self, start_sec, chords, bar_dur, step_dur, wave="pluck", vol=0.085, pattern=(0, 1, 2, 1), **kw):
        t = start_sec
        idx = 0
        for chord in chords:
            end_t = t + bar_dur
            while t < end_t - 1e-4:
                n_name = chord[pattern[idx % len(pattern)] % len(chord)]
                pan = -0.38 if (idx % 2 == 0) else 0.38
                self.add_note("melody", t, n_name, step_dur * 1.15, wave=wave, vol=vol, pan=pan, **kw)
                t += step_dur
                idx += 1

    def add_drums_grid(self, bars, beat, pattern_16, kit="rush", crash_bars=(0,)):
        """pattern_16 : liste de 16 chaînes par mesure ('k','s','c','h','o','r','sh','t1','t2')."""
        step = beat / 4.0
        kick_cache = _drum_kick(vol=0.35 if kit != "lofi" else 0.25, punch=1.05 if kit != "lofi" else 0.65)
        snare_cache = _drum_snare(self.rng, vol=0.32 if kit != "lofi" else 0.21)
        clap_cache = _drum_clap(self.rng, vol=0.26 if kit != "lofi" else 0.17)
        rim_cache = _drum_rim(vol=0.18)
        tom_hi = _drum_tom(165.0, vol=0.26, pan=0.28)
        tom_lo = _drum_tom(108.0, vol=0.26, pan=-0.28)
        crash = _drum_crash(self.rng, vol=0.17)

        for b in range(bars):
            bar_t = b * 4.0 * beat
            if b in crash_bars:
                self._add_to(self.drums, bar_t, crash)
            pat = pattern_16(b) if callable(pattern_16) else pattern_16
            for i, tokens in enumerate(pat):
                if not tokens:
                    continue
                t = bar_t + i * step
                if isinstance(tokens, str):
                    toks = tokens.split("+")
                else:
                    toks = tokens
                for tok in toks:
                    if tok == "k":
                        self._add_to(self.drums, t, kick_cache)
                        self.kick_positions.append(int(round(SAMPLE_RATE * t)))
                    elif tok == "s":
                        self._add_to(self.drums, t, snare_cache)
                    elif tok == "c":
                        self._add_to(self.drums, t, clap_cache)
                    elif tok == "h":
                        vel = 0.115 if (i % 2 == 0) else 0.072
                        self._add_to(self.drums, t, _drum_hihat(self.rng, False, vol=vel, pan=0.18 if i % 2 == 0 else -0.14))
                    elif tok == "o":
                        self._add_to(self.drums, t, _drum_hihat(self.rng, True, vol=0.11, pan=0.22))
                    elif tok == "sh":
                        self._add_to(self.drums, t, _drum_shaker(self.rng, vol=0.075, pan=-0.25 if i % 2 == 0 else 0.25))
                    elif tok == "r":
                        self._add_to(self.drums, t, rim_cache)
                    elif tok == "t1":
                        self._add_to(self.drums, t, tom_hi)
                    elif tok == "t2":
                        self._add_to(self.drums, t, tom_lo)

    def _sidechain_envelope(self, depth=0.38, release_sec=0.14):
        if depth <= 0.001 or not self.kick_positions:
            return None
        env = np.ones(self.total_n, dtype=np.float64)
        att_n = int(SAMPLE_RATE * 0.008)
        rel_n = int(SAMPLE_RATE * release_sec)
        shape = np.ones(att_n + rel_n, dtype=np.float64)
        shape[:att_n] = np.linspace(1.0, 1.0 - depth, att_n)
        rx = np.linspace(0.0, 1.0, rel_n)
        shape[att_n:] = (1.0 - depth) + depth * (1.0 - np.exp(-rx * 4.5))
        for pos in self.kick_positions:
            end = min(self.total_n, pos + len(shape))
            if end > pos:
                env[pos:end] = np.minimum(env[pos:end], shape[:end - pos])
        return env

    def render(
        self,
        is_loop=True,
        delay_sec=0.0,
        delay_wet=0.20,
        reverb_wet=0.24,
        sidechain_depth=0.32,
        headroom=0.90,
    ):
        # Sidechain sur nappes et (légèrement) basse pour le groove
        if sidechain_depth > 0.0 and self.kick_positions:
            sc_pad = self._sidechain_envelope(depth=sidechain_depth, release_sec=0.15)
            sc_bass = self._sidechain_envelope(depth=sidechain_depth * 0.45, release_sec=0.09)
            self.pads *= sc_pad[:, None]
            self.bass *= sc_bass[:, None]

        # Ping-pong delay stéréo sur la mélodie
        mel = self.melody.copy()
        if delay_sec > 0.01 and delay_wet > 0.005:
            d_n = int(round(SAMPLE_RATE * delay_sec))
            for tap in range(1, 4):
                off = d_n * tap
                if off >= self.total_n:
                    break
                gain = delay_wet * (0.56 ** (tap - 1))
                # Alterne gauche / droite à chaque écho
                if tap % 2 == 1:
                    mel[off:, 0] += self.melody[:-off, 1] * gain
                    mel[off:, 1] += self.melody[:-off, 0] * (gain * 0.65)
                else:
                    mel[off:, 0] += self.melody[:-off, 0] * (gain * 0.65)
                    mel[off:, 1] += self.melody[:-off, 1] * gain

        # Réverbe stéréo riche sur mélodie + nappes (jamais sur la sous-basse)
        wet_src = mel * 0.65 + self.pads * 0.85 + self.drums * 0.14
        rev = np.zeros_like(wet_src)
        if reverb_wet > 0.005:
            # 12 réflexions décorrelées aux temps premiers + adoucissement des aigus
            taps = (
                (0.019, 0.34, 0, 0), (0.029, 0.31, 1, 1),
                (0.043, 0.27, 0, 1), (0.059, 0.24, 1, 0),
                (0.079, 0.20, 0, 0), (0.103, 0.17, 1, 1),
                (0.131, 0.14, 0, 1), (0.163, 0.12, 1, 0),
                (0.199, 0.095, 0, 0), (0.241, 0.075, 1, 1),
                (0.283, 0.055, 0, 1), (0.337, 0.040, 1, 0),
            )
            for dt, g, s_ch, d_ch in taps:
                off = int(round(SAMPLE_RATE * dt))
                if off < self.total_n:
                    rev[off:, d_ch] += wet_src[:-off, s_ch] * (g * reverb_wet)
            # Adoucir la queue de réverbe (lissage binomial 2 passes)
            for ch in (0, 1):
                col = rev[:, ch]
                col = 0.25 * np.roll(col, -1) + 0.50 * col + 0.25 * np.roll(col, 1)
                col = 0.25 * np.roll(col, -1) + 0.50 * col + 0.25 * np.roll(col, 1)
                rev[:, ch] = col

        mix = self.drums + self.bass * 0.72 + self.pads * 1.15 + mel * 1.38 + rev

        # Bouclage mathématiquement parfait : la queue de réverbe/délai se replie sur le début !
        if is_loop:
            out = mix[:self.loop_n].copy()
            tail = mix[self.loop_n:]
            wrap_n = min(len(tail), self.loop_n)
            out[:wrap_n] += tail[:wrap_n]
        else:
            out = mix

        return _master_stereo(out, headroom=headroom, is_loop=is_loop)


def _master_stereo(stereo, headroom=0.90, is_loop=True):
    """EQ de mastering studio (FFT), saturation douce analogique et normalisation."""
    n = stereo.shape[0]
    if n < 16:
        return stereo
    freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)
    # 1. Passe-haut propre à 38 Hz (garde le punch sans bouffer le headroom)
    eq = 1.0 / np.sqrt(1.0 + (38.0 / np.maximum(freqs, 1.0)) ** 4)
    # 2. Sub/bas-grave maîtrisé (-1.5 dB sous 110 Hz pour laisser briller la mélodie)
    eq *= 1.0 - 0.18 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 10.0) / 68.0)) / 0.85) ** 2)
    # 3. Présence mélodique cristalline (+2.8 dB autour de 1.8–4.2 kHz)
    eq *= 1.0 + 0.36 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 10.0) / 2400.0)) / 1.05) ** 2)
    # 4. Air & brillance soyeuse (+2.4 dB autour de 7–11 kHz)
    eq *= 1.0 + 0.30 * np.exp(-0.5 * ((np.log2(np.maximum(freqs, 10.0) / 8500.0)) / 0.85) ** 2)
    # 5. Roll-off analogique doux au-dessus de 15.5 kHz
    eq *= 1.0 / np.sqrt(1.0 + (freqs / 15500.0) ** 4)

    mastered = np.empty_like(stereo)
    for ch in (0, 1):
        spec = np.fft.rfft(stereo[:, ch])
        mastered[:, ch] = np.fft.irfft(spec * eq, n=n)

    # Normalisation RMS/Crête + limiteur doux tanh (son riche, fort, sans saturation dure)
    rms = float(np.sqrt(np.mean(mastered * mastered)))
    peak = float(np.max(np.abs(mastered)))
    if peak > 1e-6:
        # Cible RMS dynamique tout en protégeant les crêtes
        target_rms = 0.23
        gain = min(target_rms / max(rms, 1e-4), 1.45 / peak)
        mastered *= gain
        drive = 1.35
        mastered = np.tanh(mastered * drive) / math.tanh(drive)
        p2 = float(np.max(np.abs(mastered)))
        if p2 > headroom:
            mastered *= headroom / p2

    # Anti-clic microscopique uniquement pour les jingles (les boucles sont déjà repliées)
    if not is_loop:
        fi = min(64, n // 10)
        fo = min(800, n // 4)
        mastered[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        mastered[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    return mastered


def _stereo_to_wav_bytes(stereo):
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    data = pcm.tobytes()
    nch = 2
    block = 4
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(data), b"WAVE", b"fmt ", 16, 1, nch,
        SAMPLE_RATE, SAMPLE_RATE * block, block, 16, b"data", len(data),
    )
    return header + data


# ——— Compositions rushwave-v3 : 10 thèmes stéréo 8 mesures + 4 jingles studio ———

def _build_title_track():
    """Titre — Synthwave héroïque 126 BPM en Mi mineur (Em - C - G - D / Em - C - Am - B7)."""
    beat = 60.0 / 126.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=101)

    chords = [
        ("E3", "G3", "B3", "E4"),
        ("C3", "E3", "G3", "C4"),
        ("G3", "B3", "D4", "G4"),
        ("D3", "F#3", "A3", "D4"),
        ("E3", "G3", "B3", "E4"),
        ("C3", "E3", "G3", "E4"),
        ("A3", "C4", "E4", "A4"),
        ("B2", "D#3", "F#3", "B3"),
    ]
    bass_roots = ("E2", "C2", "G2", "D2", "E2", "C2", "A2", "B1")

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.04, wave="supersaw", vol=0.055, attack=0.08, release=0.22, brightness=0.85)
        c.add_chord("pads", i * bar, ch[:3], bar * 1.05, wave="pad", vol=0.052, attack=0.16, release=0.30)
        # Basse 8ème pulsante avec saut d'octave
        root = bass_roots[i]
        oct_up = root[:-1] + str(int(root[-1]) + 1)
        for s in range(8):
            note = oct_up if s in (3, 7) else root
            c.add_note("bass", i * bar + s * (beat / 2.0), note, beat * 0.44, wave="bass", vol=0.19, attack=0.005, release=0.05, brightness=0.95)

    # Arpège synthwave brillant
    arp_chords = [
        ("E4", "G4", "B4", "E5"), ("C4", "E4", "G4", "C5"),
        ("G4", "B4", "D5", "G5"), ("D4", "F#4", "A4", "D5"),
        ("E4", "G4", "B4", "E5"), ("C4", "E4", "G4", "C5"),
        ("A4", "C5", "E5", "A5"), ("B4", "D#5", "F#5", "B5"),
    ]
    c.add_arp(0.0, arp_chords, bar, beat / 4.0, wave="pluck", vol=0.068, pattern=(0, 1, 2, 3, 2, 1), brightness=1.15)

    # Mélodie thème A + thème B héroïque
    lead = [
        # Mesures 1-4 (A)
        ("E5", 1.0), ("G5", 0.5), ("B5", 1.0), ("A5", 0.5), ("G5", 1.0),
        ("E5", 0.5), ("G5", 0.5), ("C6", 1.5), ("B5", 0.5), ("G5", 1.0),
        ("D5", 0.5), ("G5", 0.5), ("B5", 1.0), ("A5", 0.5), ("G5", 0.5), ("F#5", 1.0),
        ("A5", 1.0), ("F#5", 0.5), ("D5", 1.5), (".", 1.0),
        # Mesures 5-8 (B : envolée)
        ("E5", 0.5), ("F#5", 0.5), ("G5", 1.0), ("B5", 1.0), ("E6", 1.0),
        ("D6", 0.5), ("C6", 1.0), ("B5", 0.5), ("G5", 1.0), ("E5", 1.0),
        ("A5", 1.0), ("B5", 0.5), ("C6", 1.0), ("B5", 0.5), ("A5", 1.0),
        ("B5", 1.5), ("F#5", 0.5), ("D#5", 1.0), ("B4", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="lead", vol=0.19, pan=0.05, gate=1.06, attack=0.012, release=0.12, vibrato=0.0045)

    def drums(b):
        base = [
            "k", "h", "h", "h", "s+c", "h", "o", "h",
            "k", "h", "k", "h", "s+c", "h", "h", "o",
        ]
        if b == 7:
            base[12] = "s+t1"
            base[14] = "t2"
            base[15] = "s"
        return base

    c.add_drums_grid(8, beat, drums, crash_bars=(0, 4))
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.22, reverb_wet=0.28, sidechain_depth=0.36)


def _build_menu_track():
    """Menu — Neon-funk entraînant 118 BPM en Ré mineur (Dm7 - Bbmaj7 - Fmaj7 - C / Dm7 - Gm7 - Bb - A7)."""
    beat = 60.0 / 118.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=102)

    chords = [
        ("D3", "F3", "A3", "C4"),
        ("Bb2", "D3", "F3", "A3"),
        ("F3", "A3", "C4", "E4"),
        ("C3", "E3", "G3", "C4"),
        ("D3", "F3", "A3", "C4"),
        ("G3", "Bb3", "D4", "F4"),
        ("Bb2", "D3", "F3", "A3"),
        ("A2", "C#3", "E3", "G3"),
    ]
    bass_lines = [
        [("D2", 0.75), ("D3", 0.25), (".", 0.5), ("D2", 0.5), ("F2", 0.5), ("A2", 0.5), ("C3", 0.5), ("A2", 0.5)],
        [("Bb1", 0.75), ("Bb2", 0.25), (".", 0.5), ("Bb1", 0.5), ("D2", 0.5), ("F2", 0.5), ("A2", 0.5), ("F2", 0.5)],
        [("F2", 0.75), ("F3", 0.25), (".", 0.5), ("F2", 0.5), ("A2", 0.5), ("C3", 0.5), ("G2", 0.5), ("A2", 0.5)],
        [("C2", 0.75), ("C3", 0.25), (".", 0.5), ("C2", 0.5), ("E2", 0.5), ("G2", 0.5), ("A2", 0.5), ("C3", 0.5)],
    ]

    for i, ch in enumerate(chords):
        # Accords Rhodes syncopés funky
        c.add_chord("pads", i * bar, ch, beat * 1.6, wave="rhodes", vol=0.075, strum=0.015, attack=0.008, release=0.20)
        c.add_chord("pads", i * bar + beat * 2.5, ch, beat * 1.3, wave="rhodes", vol=0.068, strum=0.012, attack=0.008, release=0.18)
        c.add_chord("pads", i * bar, ch[:3], bar * 1.02, wave="pad", vol=0.036, attack=0.18, release=0.26)
        bl = bass_lines[i % 4] if i < 4 else [
            (ch[0][:-1] + "2", 0.75), (ch[0], 0.25), (".", 0.5),
            (ch[0][:-1] + "2", 0.5), (ch[1][:-1] + "2", 0.5), (ch[2][:-1] + "2", 0.5),
            (ch[0], 0.5), (ch[2][:-1] + "2", 0.5),
        ]
        c.add_sequence("bass", bl, start_sec=i * bar, step_unit=beat, wave="bass", vol=0.20, gate=0.88, attack=0.005, release=0.06, brightness=1.05)

    # Lead pluck pétillant et accrocheur
    lead = [
        ("A4", 0.5), ("D5", 0.5), ("F5", 0.75), ("E5", 0.75), ("D5", 0.5), ("C5", 1.0),
        ("D5", 0.5), ("F5", 0.5), ("A5", 1.0), ("G5", 0.5), ("F5", 0.5), ("D5", 1.0),
        ("C5", 0.5), ("F5", 0.5), ("A5", 0.75), ("G5", 0.75), ("F5", 0.5), ("E5", 1.0),
        ("G5", 0.5), ("E5", 0.5), ("C5", 1.5), (".", 1.5),
        # Phrase B
        ("D5", 0.5), ("F5", 0.5), ("A5", 1.0), ("C6", 0.5), ("A5", 0.5), ("F5", 1.0),
        ("G5", 0.5), ("Bb5", 0.5), ("D6", 1.0), ("C6", 0.5), ("Bb5", 0.5), ("A5", 1.0),
        ("F5", 0.5), ("A5", 0.5), ("D6", 1.0), ("C6", 0.5), ("A5", 0.5), ("F5", 1.0),
        ("E5", 0.5), ("A5", 0.5), ("C#6", 1.0), ("A5", 1.0), ("G5", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="pluck", vol=0.21, pan=-0.06, gate=1.05, brightness=1.2)

    # Cloches FM de réponse sur les mesures paires
    bells = [
        (".", 3.0), ("A5", 0.5), ("C6", 0.5),
        (".", 3.0), ("F5", 0.5), ("A5", 0.5),
        (".", 3.0), ("C6", 0.5), ("E6", 0.5),
        (".", 2.5), ("G5", 0.5), ("A5", 0.5), ("C6", 0.5),
    ] * 2
    c.add_sequence("melody", bells, step_unit=beat, wave="fm_bell", vol=0.09, pan=0.35, gate=1.35, attack=0.005, release=0.25)

    def drums(b):
        return [
            "k", "sh", "h", "sh", "c+s", "sh", "h", "k",
            ".", "sh", "k", "h", "c+s", "sh", "o", "h",
        ]

    c.add_drums_grid(8, beat, drums, crash_bars=(0,))
    return c.render(is_loop=True, delay_sec=beat * 0.5, delay_wet=0.18, reverb_wet=0.24, sidechain_depth=0.26)


def _build_hub_track():
    """Hub — Lo-fi cosmique apaisant 96 BPM en Sol majeur (Gmaj7 - Em7 - Cmaj7 - D6)."""
    beat = 60.0 / 96.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=103)

    chords = [
        ("G3", "B3", "D4", "F#4"),
        ("E3", "G3", "B3", "D4"),
        ("C3", "E3", "G3", "B3"),
        ("D3", "F#3", "A3", "B3"),
    ] * 2
    bass = ("G2", "E2", "C2", "D2") * 2

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.06, wave="pad", vol=0.068, attack=0.28, release=0.45, spread=0.72)
        c.add_chord("pads", i * bar, ch, beat * 3.4, wave="rhodes", vol=0.055, strum=0.035, attack=0.015, release=0.38)
        c.add_note("bass", i * bar, bass[i], beat * 2.4, wave="sub", vol=0.19, attack=0.02, release=0.22)
        c.add_note("bass", i * bar + beat * 2.5, bass[i], beat * 1.4, wave="sub", vol=0.15, attack=0.02, release=0.18)

    # Mélodie célesta / cloches FM planantes
    lead = [
        ("B4", 1.5), ("D5", 0.5), ("F#5", 1.5), ("E5", 0.5),
        ("D5", 1.5), ("B4", 0.5), ("G4", 2.0),
        ("E5", 1.0), ("G5", 1.0), ("F#5", 1.0), ("D5", 1.0),
        ("E5", 1.5), ("D5", 0.5), ("A4", 2.0),
        ("G5", 1.5), ("F#5", 0.5), ("D5", 1.5), ("B4", 0.5),
        ("E5", 1.5), ("D5", 0.5), ("B4", 2.0),
        ("C5", 1.0), ("E5", 1.0), ("G5", 1.0), ("B5", 1.0),
        ("A5", 1.5), ("F#5", 0.5), ("D5", 2.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="fm_bell", vol=0.145, pan=0.12, gate=1.35, attack=0.012, release=0.35, brightness=0.88)

    # Arpège doux en arrière-plan
    c.add_arp(0.0, [("G4", "B4", "D5", "F#5"), ("E4", "G4", "B4", "D5"), ("C4", "E4", "G4", "B4"), ("D4", "F#4", "A4", "D5")] * 2,
              bar, beat / 2.0, wave="rhodes", vol=0.048, pattern=(0, 2, 1, 3), attack=0.015, release=0.22)

    def drums(b):
        return [
            "k", ".", "sh", ".", "r", ".", "sh", ".",
            ".", ".", "k", "sh", "r", ".", "sh", ".",
        ]

    c.add_drums_grid(8, beat, drums, kit="lofi", crash_bars=())
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.24, reverb_wet=0.38, sidechain_depth=0.14)


def _build_game_track():
    """Partie — Rushwave arcade haute énergie 138 BPM en Mi mineur (Em - C - D - Bm / Em - G - A - B)."""
    beat = 60.0 / 138.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=104)

    chords = [
        ("E3", "G3", "B3"), ("C3", "E3", "G3"),
        ("D3", "F#3", "A3"), ("B2", "D3", "F#3"),
        ("E3", "G3", "B3"), ("G3", "B3", "D4"),
        ("A3", "C4", "E4"), ("B2", "D#3", "F#3"),
    ]
    roots = ("E2", "C2", "D2", "B1", "E2", "G2", "A2", "B1")

    for i, ch in enumerate(chords):
        # Supersaw stabs rythmiques
        c.add_chord("pads", i * bar, ch, beat * 1.8, wave="supersaw", vol=0.055, attack=0.015, release=0.14, brightness=1.05)
        c.add_chord("pads", i * bar + beat * 2.0, ch, beat * 1.8, wave="supersaw", vol=0.048, attack=0.02, release=0.16, brightness=0.95)
        # Basse 16ème galopante (octave pump arcade !)
        r = roots[i]
        r_hi = r[:-1] + str(int(r[-1]) + 1)
        for s in range(16):
            if s % 4 == 0:
                note, v = r, 0.21
            elif s % 4 == 2:
                note, v = r_hi, 0.16
            elif s % 4 == 3:
                note, v = r, 0.15
            else:
                continue
            c.add_note("bass", i * bar + s * (beat / 4.0), note, beat * 0.24, wave="bass", vol=v, attack=0.004, release=0.04, brightness=1.15)

    # Arpège 16ème nerveux
    arp_ch = [
        ("E4", "G4", "B4", "E5"), ("C4", "E4", "G4", "C5"),
        ("D4", "F#4", "A4", "D5"), ("B3", "D4", "F#4", "B4"),
        ("E4", "G4", "B4", "E5"), ("G4", "B4", "D5", "G5"),
        ("A4", "C5", "E5", "A5"), ("B4", "D#5", "F#5", "B5"),
    ]
    c.add_arp(0.0, arp_ch, bar, beat / 4.0, wave="pluck", vol=0.062, pattern=(0, 2, 1, 3), brightness=1.25)

    # Lead arcade électrisant (phrase A syncopée + phrase B envolée)
    lead = [
        ("E5", 0.5), ("B4", 0.5), ("G5", 0.75), ("F#5", 0.75), ("E5", 0.5), ("D5", 1.0),
        ("C5", 0.5), ("E5", 0.5), ("G5", 0.75), ("B5", 0.75), ("A5", 0.5), ("G5", 1.0),
        ("F#5", 0.5), ("A5", 0.5), ("D6", 1.0), ("C6", 0.5), ("B5", 0.5), ("A5", 1.0),
        ("B5", 0.5), ("F#5", 0.5), ("D5", 1.0), ("F#5", 1.0), ("B5", 1.0),
        # Phrase B (intensité maximale)
        ("E6", 0.5), ("B5", 0.5), ("G5", 0.5), ("E5", 0.5), ("G5", 0.5), ("B5", 0.5), ("E6", 1.0),
        ("D6", 0.5), ("B5", 0.5), ("G5", 1.0), ("B5", 0.5), ("D6", 0.5), ("G6", 1.0),
        ("E6", 0.5), ("C6", 0.5), ("A5", 0.75), ("B5", 0.75), ("C6", 0.5), ("E6", 1.0),
        ("D#6", 0.75), ("B5", 0.75), ("F#5", 0.5), ("B5", 1.0), ("D#6", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="chip", vol=0.18, pan=0.0, gate=0.95, attack=0.006, release=0.07, vibrato=0.004)
    # Doublage lead doux à l'octave inférieure en phrase B pour l'impact
    c.add_sequence("melody", [
        ("E5", 1.0), ("G5", 1.0), ("B5", 2.0),
        ("D5", 1.0), ("G5", 1.0), ("B5", 2.0),
        ("A5", 1.0), ("C5", 1.0), ("E5", 2.0),
        ("B5", 2.0), ("F#5", 2.0),
    ], start_sec=bar * 4.0, step_unit=beat, wave="lead", vol=0.11, pan=-0.22, gate=1.05)

    def drums(b):
        pat = [
            "k", "h", "o", "h", "s+c", "h", "k", "h",
            "k", "h", "o", "k", "s+c", "h", "h", "o",
        ]
        if b == 3:
            pat[13] = "s"
            pat[14] = "t1"
            pat[15] = "t2"
        elif b == 7:
            pat[12] = "s+k"
            pat[13] = "t1"
            pat[14] = "s"
            pat[15] = "t2+s"
        return pat

    c.add_drums_grid(8, beat, drums, crash_bars=(0, 4))
    return c.render(is_loop=True, delay_sec=beat * 0.5, delay_wet=0.16, reverb_wet=0.20, sidechain_depth=0.40)


def _build_adventure_track():
    """Aventure — Quête épique 124 BPM en Ré Dorien (Dm - C - Bb - A / Dm - F - G - A)."""
    beat = 60.0 / 124.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=105)

    chords = [
        ("D3", "F3", "A3", "D4"),
        ("C3", "E3", "G3", "C4"),
        ("Bb2", "D3", "F3", "Bb3"),
        ("A2", "C#3", "E3", "A3"),
        ("D3", "F3", "A3", "D4"),
        ("F3", "A3", "C4", "F4"),
        ("G3", "B3", "D4", "G4"),
        ("A2", "C#3", "E3", "A3"),
    ]
    roots = ("D2", "C2", "Bb1", "A1", "D2", "F2", "G2", "A1")

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.06, wave="pad", vol=0.066, attack=0.14, release=0.28, spread=0.72)
        c.add_chord("pads", i * bar, ch, bar * 1.02, wave="supersaw", vol=0.042, attack=0.10, release=0.22, brightness=0.82)
        # Basse épique en rythme de marche (noire pointée - croche - blanche)
        r = roots[i]
        c.add_note("bass", i * bar, r, beat * 1.4, wave="bass", vol=0.21, brightness=0.9)
        c.add_note("bass", i * bar + beat * 1.5, r, beat * 0.45, wave="bass", vol=0.17, brightness=0.9)
        c.add_note("bass", i * bar + beat * 2.0, r, beat * 1.85, wave="bass", vol=0.20, brightness=0.85)

    # Mélodie héroïque avec envolées et cloches cristallines
    lead = [
        ("D5", 1.0), ("F5", 0.5), ("A5", 1.5), ("G5", 1.0),
        ("E5", 1.0), ("G5", 0.5), ("C6", 1.5), ("G5", 1.0),
        ("F5", 1.0), ("D5", 0.5), ("Bb5", 1.5), ("A5", 1.0),
        ("A5", 1.5), ("G5", 0.5), ("E5", 2.0),
        # Section B (triomphante)
        ("D5", 0.5), ("E5", 0.5), ("F5", 1.0), ("A5", 1.0), ("D6", 1.0),
        ("C6", 1.5), ("A5", 0.5), ("F5", 1.0), ("C6", 1.0),
        ("B5", 1.0), ("G5", 0.5), ("D6", 1.5), ("B5", 1.0),
        ("A5", 1.5), ("C#6", 0.5), ("E6", 1.5), ("A5", 0.5),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="lead", vol=0.20, pan=0.04, gate=1.08, vibrato=0.0055, brightness=1.10)
    c.add_arp(0.0, chords, bar, beat / 2.0, wave="fm_bell", vol=0.058, pattern=(0, 1, 2, 3), brightness=0.95)

    def drums(b):
        pat = [
            "k", ".", "h", "t2", "s", ".", "k", "h",
            "k", "t1", "h", ".", "s+c", ".", "t2", "h",
        ]
        if b in (3, 7):
            pat[12] = "s"
            pat[13] = "t1"
            pat[14] = "t1"
            pat[15] = "t2+k"
        return pat

    c.add_drums_grid(8, beat, drums, crash_bars=(0, 4))
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.22, reverb_wet=0.32, sidechain_depth=0.26)


def _build_ghost_hunt_track():
    """Mode Fantôme — Darksynth tendu & furtif 132 BPM en Do mineur phrygien (Cm - Db - Fm - G7)."""
    beat = 60.0 / 132.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=106)

    chords = [
        ("C3", "Eb3", "G3"), ("Db3", "F3", "Ab3"),
        ("F3", "Ab3", "C4"), ("G2", "B2", "D3", "F3"),
        ("C3", "Eb3", "G3"), ("Ab2", "C3", "Eb3"),
        ("Bb2", "Db3", "F3"), ("G2", "B2", "D3", "G3"),
    ]
    roots = ("C2", "Db2", "F2", "G1", "C2", "Ab1", "Bb1", "G1")

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.05, wave="pad", vol=0.060, attack=0.16, release=0.30, spread=0.75)
        r = roots[i]
        for s in range(8):
            if s in (0, 2, 3, 5, 6):
                c.add_note("bass", i * bar + s * (beat / 2.0), r, beat * 0.42, wave="bass", vol=0.22, brightness=1.18)

    # Arpège mystérieux en cloche FM
    arp_ch = [
        ("C5", "Eb5", "G5", "B5"), ("Db5", "F5", "Ab5", "C6"),
        ("F5", "Ab5", "C6", "Eb6"), ("G4", "B4", "D5", "F5"),
    ] * 2
    c.add_arp(0.0, arp_ch, bar, beat / 2.0, wave="fm_bell", vol=0.065, pattern=(0, 2, 1, 3), brightness=1.05)

    # Lead darksynth furtif
    lead = [
        ("C5", 0.5), ("Eb5", 0.5), ("G5", 1.0), ("F#5", 0.5), ("G5", 1.5),
        ("Ab5", 0.5), ("F5", 0.5), ("Db5", 1.5), (".", 1.5),
        ("C5", 0.5), ("F5", 0.5), ("Ab5", 1.0), ("G5", 0.5), ("F5", 0.5), ("Eb5", 1.0),
        ("D5", 1.0), ("B4", 0.5), ("G4", 1.5), (".", 1.0),
        # Phrase B
        ("C6", 0.5), ("B5", 0.5), ("G5", 1.0), ("Eb5", 0.5), ("G5", 0.5), ("C6", 1.0),
        ("Db6", 0.5), ("C6", 0.5), ("Ab5", 1.0), ("F5", 1.0), ("Eb5", 1.0),
        ("Bb5", 0.5), ("Ab5", 0.5), ("F5", 1.0), ("Db5", 1.0), ("F5", 1.0),
        ("G5", 1.0), ("F5", 0.5), ("D5", 0.5), ("B4", 1.0), ("G4", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="lead", vol=0.18, pan=-0.05, gate=0.98, vibrato=0.005, brightness=1.05)

    def drums(b):
        return [
            "k", "h", "h", "h", "s", "h", "k", "h",
            ".", "k", "h", "o", "s+c", "h", "h", "k",
        ]

    c.add_drums_grid(8, beat, drums, crash_bars=(0, 4))
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.26, reverb_wet=0.30, sidechain_depth=0.36)


def _build_shop_track():
    """Magasin — Jazz-arcade sautillant 110 BPM en Fa majeur (Fmaj7 - Dm7 - Gm7 - C9)."""
    beat = 60.0 / 110.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=107)

    chords = [
        ("F3", "A3", "C4", "E4"),
        ("D3", "F3", "A3", "C4"),
        ("G3", "Bb3", "D4", "F4"),
        ("C3", "E3", "G3", "Bb3", "D4"),
    ] * 2
    walk_bass = [
        [("F2", 1.0), ("A2", 1.0), ("C3", 1.0), ("E2", 1.0)],
        [("D2", 1.0), ("F2", 1.0), ("A2", 1.0), ("C3", 1.0)],
        [("G2", 1.0), ("Bb2", 1.0), ("D3", 1.0), ("F2", 1.0)],
        [("C2", 1.0), ("E2", 1.0), ("G2", 1.0), ("Bb2", 1.0)],
    ] * 2

    for i, ch in enumerate(chords):
        # Comping Rhodes jazzy chaleureux
        c.add_chord("pads", i * bar, ch[:4], beat * 1.3, wave="rhodes", vol=0.072, strum=0.018, release=0.22)
        c.add_chord("pads", i * bar + beat * 1.5, ch[:4], beat * 0.9, wave="rhodes", vol=0.055, strum=0.012, release=0.16)
        c.add_chord("pads", i * bar + beat * 2.5, ch[:4], beat * 1.3, wave="rhodes", vol=0.068, strum=0.018, release=0.22)
        c.add_sequence("bass", walk_bass[i], start_sec=i * bar, step_unit=beat, wave="bass", vol=0.19, gate=0.86, brightness=0.82)

    # Mélodie marimba / pluck joyeuse
    lead = [
        ("A4", 0.5), ("C5", 0.5), ("F5", 1.0), ("E5", 0.5), ("D5", 0.5), ("C5", 1.0),
        ("D5", 0.5), ("F5", 0.5), ("A5", 1.0), ("G5", 0.5), ("F5", 0.5), ("D5", 1.0),
        ("G5", 0.5), ("F5", 0.5), ("D5", 0.5), ("Bb4", 0.5), ("D5", 1.0), ("F5", 1.0),
        ("E5", 0.5), ("G5", 0.5), ("Bb5", 1.0), ("A5", 0.5), ("G5", 0.5), ("E5", 1.0),
        # Phrase B
        ("C5", 0.5), ("F5", 0.5), ("A5", 1.0), ("C6", 1.0), ("A5", 1.0),
        ("A5", 0.5), ("G5", 0.5), ("F5", 1.0), ("D5", 1.0), ("A4", 1.0),
        ("Bb4", 0.5), ("D5", 0.5), ("G5", 1.0), ("A5", 0.5), ("Bb5", 0.5), ("A5", 1.0),
        ("G5", 1.0), ("E5", 0.5), ("C5", 1.5), (".", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="pluck", vol=0.19, pan=0.06, gate=0.95, brightness=1.15)

    def drums(b):
        return [
            "k", ".", "sh", "h", "r", ".", "sh", "h",
            "k", ".", "sh", "k", "r+c", ".", "o", "sh",
        ]

    c.add_drums_grid(8, beat, drums, kit="lofi", crash_bars=())
    return c.render(is_loop=True, delay_sec=beat * 0.5, delay_wet=0.15, reverb_wet=0.22, sidechain_depth=0.16)


def _build_boutique_track():
    """Boutique — Lounge brillant & scintillant 114 BPM en La majeur (Amaj7 - F#m7 - Dmaj7 - E6)."""
    beat = 60.0 / 114.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=108)

    chords = [
        ("A3", "C#4", "E4", "G#4"),
        ("F#3", "A3", "C#4", "E4"),
        ("D3", "F#3", "A3", "C#4"),
        ("E3", "G#3", "B3", "C#4"),
    ] * 2
    roots = ("A2", "F#2", "D2", "E2") * 2

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.06, wave="pad", vol=0.062, attack=0.22, release=0.38, spread=0.72)
        c.add_chord("pads", i * bar, ch, beat * 2.4, wave="rhodes", vol=0.062, strum=0.025, release=0.30)
        c.add_note("bass", i * bar, roots[i], beat * 1.8, wave="sub", vol=0.19, release=0.16)
        c.add_note("bass", i * bar + beat * 2.0, roots[i], beat * 0.85, wave="sub", vol=0.15, release=0.12)
        c.add_note("bass", i * bar + beat * 3.0, roots[i], beat * 0.90, wave="sub", vol=0.16, release=0.12)

    # Cascades de cloches scintillantes
    sparkle_ch = [
        ("A4", "C#5", "E5", "G#5", "B5"),
        ("F#4", "A4", "C#5", "E5", "A5"),
        ("D4", "F#4", "A4", "C#5", "E5"),
        ("E4", "G#4", "B4", "E5", "G#5"),
    ] * 2
    c.add_arp(0.0, sparkle_ch, bar, beat / 2.0, wave="fm_bell", vol=0.062, pattern=(0, 1, 2, 3, 4, 3, 2, 1), brightness=1.15)

    lead = [
        ("E5", 1.0), ("G#5", 0.5), ("A5", 1.5), ("B5", 1.0),
        ("C#6", 1.0), ("B5", 0.5), ("A5", 1.5), ("F#5", 1.0),
        ("A5", 1.0), ("F#5", 0.5), ("D5", 1.5), ("E5", 1.0),
        ("G#5", 1.5), ("B5", 0.5), ("E5", 2.0),
        ("C#6", 1.0), ("B5", 0.5), ("A5", 1.5), ("E5", 1.0),
        ("A5", 1.0), ("C#6", 0.5), ("E6", 1.5), ("C#6", 1.0),
        ("B5", 1.0), ("A5", 0.5), ("F#5", 1.5), ("A5", 1.0),
        ("G#5", 1.5), ("F#5", 0.5), ("E5", 2.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="fm_bell", vol=0.14, pan=-0.10, gate=1.30, release=0.32)

    def drums(b):
        return [
            "k", ".", "sh", ".", "c", ".", "sh", "h",
            ".", ".", "k", "sh", "c", ".", "sh", "o",
        ]

    c.add_drums_grid(8, beat, drums, kit="lofi", crash_bars=())
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.26, reverb_wet=0.34, sidechain_depth=0.18)


def _build_pass_track():
    """Passe — Cyber-hymne triomphant 128 BPM en Si mineur (Bm - G - D - A / Bm - G - Em - F#)."""
    beat = 60.0 / 128.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=109)

    chords = [
        ("B2", "D3", "F#3", "B3"),
        ("G2", "B2", "D3", "G3"),
        ("D3", "F#3", "A3", "D4"),
        ("A2", "C#3", "E3", "A3"),
        ("B2", "D3", "F#3", "B3"),
        ("G2", "B2", "D3", "G3"),
        ("E3", "G3", "B3", "E4"),
        ("F#2", "A#2", "C#3", "F#3"),
    ]
    roots = ("B1", "G1", "D2", "A1", "B1", "G1", "E2", "F#1")

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.04, wave="supersaw", vol=0.058, attack=0.06, release=0.20, brightness=1.0)
        r = roots[i]
        r_hi = r[:-1] + str(int(r[-1]) + 1)
        for s in range(8):
            note = r_hi if s in (2, 6) else r
            c.add_note("bass", i * bar + s * (beat / 2.0), note, beat * 0.44, wave="bass", vol=0.20, brightness=1.05)

    lead = [
        ("B4", 0.5), ("D5", 0.5), ("F#5", 1.0), ("B5", 1.0), ("A5", 1.0),
        ("G5", 1.0), ("F#5", 0.5), ("D5", 1.5), ("B4", 1.0),
        ("D5", 0.5), ("F#5", 0.5), ("A5", 1.0), ("D6", 1.0), ("C#6", 1.0),
        ("A5", 1.5), ("E5", 0.5), ("A5", 2.0),
        ("B5", 0.5), ("C#6", 0.5), ("D6", 1.0), ("F#6", 1.0), ("E6", 1.0),
        ("D6", 1.0), ("B5", 0.5), ("G5", 1.5), ("B5", 1.0),
        ("E6", 1.0), ("D6", 0.5), ("B5", 1.5), ("G5", 1.0),
        ("F#5", 1.0), ("A#5", 0.5), ("C#6", 1.5), ("F#6", 1.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="lead", vol=0.19, pan=0.04, gate=1.05, vibrato=0.0045, brightness=1.12)
    c.add_arp(0.0, [
        ("B4", "D5", "F#5", "B5"), ("G4", "B4", "D5", "G5"),
        ("D4", "F#4", "A4", "D5"), ("A4", "C#5", "E5", "A5"),
    ] * 2, bar, beat / 4.0, wave="pluck", vol=0.055, pattern=(0, 1, 2, 3), brightness=1.15)

    def drums(b):
        return [
            "k", "h", "o", "h", "s+c", "h", "h", "h",
            "k", "h", "k", "h", "s+c", "h", "o", "h",
        ]

    c.add_drums_grid(8, beat, drums, crash_bars=(0, 4))
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.20, reverb_wet=0.26, sidechain_depth=0.38)


def _build_creative_track():
    """Créatif — Studio lumineux & inspirant 102 BPM en Do majeur (Cmaj7 - Am7 - Fmaj7 - G6)."""
    beat = 60.0 / 102.0
    bar = beat * 4.0
    c = _TrackCanvas(bar * 8.0, seed=110)

    chords = [
        ("C3", "E3", "G3", "B3"),
        ("A2", "C3", "E3", "G3"),
        ("F2", "A2", "C3", "E3"),
        ("G2", "B2", "D3", "E3"),
    ] * 2
    roots = ("C2", "A1", "F2", "G2") * 2

    for i, ch in enumerate(chords):
        c.add_chord("pads", i * bar, ch, bar * 1.08, wave="pad", vol=0.064, attack=0.26, release=0.45, spread=0.75)
        c.add_chord("pads", i * bar, ch, beat * 3.5, wave="rhodes", vol=0.055, strum=0.04, release=0.36)
        c.add_note("bass", i * bar, roots[i], bar * 0.95, wave="sub", vol=0.17, attack=0.04, release=0.30)

    arp_ch = [
        ("C4", "E4", "G4", "B4", "E5"),
        ("A4", "C5", "E5", "G5", "C6"),
        ("F4", "A4", "C5", "E5", "A5"),
        ("G4", "B4", "D5", "G5", "B5"),
    ] * 2
    c.add_arp(0.0, arp_ch, bar, beat / 2.0, wave="pluck", vol=0.072, pattern=(0, 1, 2, 3, 4, 2, 3, 1), brightness=1.0)

    lead = [
        ("E5", 1.5), ("G5", 0.5), ("B5", 1.5), ("G5", 0.5),
        ("A5", 1.5), ("E5", 0.5), ("C5", 2.0),
        ("F5", 1.0), ("A5", 1.0), ("G5", 1.0), ("E5", 1.0),
        ("D5", 1.5), ("G5", 0.5), ("B4", 2.0),
        ("G5", 1.5), ("C6", 0.5), ("B5", 1.5), ("G5", 0.5),
        ("E5", 1.5), ("C5", 0.5), ("A4", 2.0),
        ("C5", 1.0), ("E5", 1.0), ("A5", 1.0), ("G5", 1.0),
        ("G5", 1.5), ("E5", 0.5), ("D5", 2.0),
    ]
    c.add_sequence("melody", lead, step_unit=beat, wave="fm_bell", vol=0.135, pan=0.08, gate=1.35, release=0.36, brightness=0.92)

    def drums(b):
        return [
            "k", ".", "sh", ".", ".", ".", "r", ".",
            ".", ".", "sh", ".", "k", ".", "sh", ".",
        ]

    c.add_drums_grid(8, beat, drums, kit="lofi", crash_bars=())
    return c.render(is_loop=True, delay_sec=beat * 0.75, delay_wet=0.25, reverb_wet=0.38, sidechain_depth=0.10)


# ——— Jingles studio stéréo ———

def _build_victory_jingle():
    """Victoire — Fanfare héroïque stéréo (E-G-B-E + accord supersaw + crash + cloches)."""
    c = _TrackCanvas(1.9, tail_sec=0.8, seed=201)
    c._add_to(c.drums, 0.36, _drum_crash(c.rng, vol=0.18))
    c._add_to(c.drums, 0.0, _drum_kick(vol=0.45))
    c._add_to(c.drums, 0.36, _drum_kick(vol=0.52))
    c.add_chord("pads", 0.36, ("E3", "G#3", "B3", "E4"), 1.35, wave="supersaw", vol=0.09, attack=0.03, release=0.45)
    c.add_note("bass", 0.36, "E2", 1.25, wave="bass", vol=0.24, release=0.35)
    notes = [
        ("E5", 0.11), ("G#5", 0.11), ("B5", 0.14), ("E6", 0.95),
    ]
    c.add_sequence("melody", notes, step_unit=1.0, wave="lead", vol=0.22, gate=1.10, vibrato=0.005)
    # Étincelles finales
    for idx, n in enumerate(("E5", "G#5", "B5", "E6", "G#6", "B6")):
        c.add_note("melody", 0.38 + idx * 0.055, n, 0.65, wave="fm_bell", vol=0.11, pan=-0.5 + 0.2 * idx, release=0.35)
    return c.render(is_loop=False, delay_sec=0.18, delay_wet=0.22, reverb_wet=0.36, sidechain_depth=0.0)


def _build_defeat_jingle():
    """Défaite — Cadence descendante dramatique avec sub drop."""
    c = _TrackCanvas(1.8, tail_sec=0.6, seed=202)
    c.add_chord("pads", 0.0, ("E3", "G3", "B3"), 0.55, wave="pad", vol=0.08, attack=0.04, release=0.25)
    c.add_chord("pads", 0.45, ("D3", "F#3", "A3"), 0.55, wave="pad", vol=0.075, attack=0.04, release=0.25)
    c.add_chord("pads", 0.90, ("B2", "D3", "F#3"), 0.85, wave="pad", vol=0.08, attack=0.05, release=0.45)
    c.add_note("bass", 0.0, "E2", 0.48, wave="sub", vol=0.22)
    c.add_note("bass", 0.45, "D2", 0.48, wave="sub", vol=0.22)
    c.add_note("bass", 0.90, "B1", 0.85, wave="sub", vol=0.24, release=0.40)
    notes = [("B4", 0.22), ("A4", 0.22), ("G4", 0.22), ("F#4", 0.24), ("E4", 0.25), ("B3", 0.65)]
    c.add_sequence("melody", notes, step_unit=1.0, wave="rhodes", vol=0.20, gate=1.15, release=0.28)
    return c.render(is_loop=False, delay_sec=0.20, delay_wet=0.16, reverb_wet=0.36, sidechain_depth=0.0)


def _build_success_jingle():
    """Succès / Trophée — Carillon lumineux 9ème majeure."""
    c = _TrackCanvas(1.05, tail_sec=0.55, seed=203)
    c.add_chord("pads", 0.0, ("E4", "G#4", "B4"), 0.85, wave="pad", vol=0.065, attack=0.03, release=0.35)
    for idx, (n, off) in enumerate((("B4", 0.0), ("E5", 0.07), ("G#5", 0.14), ("B5", 0.21), ("F#6", 0.28), ("E6", 0.28))):
        c.add_note("melody", off, n, 0.55, wave="fm_bell", vol=0.18, pan=-0.4 + 0.18 * idx, release=0.32, brightness=1.15)
    return c.render(is_loop=False, delay_sec=0.14, delay_wet=0.20, reverb_wet=0.34, sidechain_depth=0.0)


def _build_death_jingle():
    """Perte de vie — Impact arcade punchy + chute synthé expressive."""
    c = _TrackCanvas(0.95, tail_sec=0.35, seed=204)
    c._add_to(c.drums, 0.0, _drum_kick(vol=0.62, punch=1.25))
    c._add_to(c.drums, 0.0, _drum_snare(c.rng, vol=0.34))
    # Glissando descendant expressif
    dur = 0.62
    n = int(SAMPLE_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    freqs = 660.0 * ((115.0 / 660.0) ** (t / dur))
    freqs *= 1.0 + 0.04 * np.sin(2.0 * math.pi * 18.0 * t)
    ph = 2.0 * math.pi * np.cumsum(freqs) / SAMPLE_RATE
    sig = (np.sin(ph) + 0.40 * np.sin(2.0 * ph) + 0.18 * np.sin(3.0 * ph))
    env = (1.0 - np.exp(-t * 160.0)) * np.exp(-t * 4.0)
    c._add_to(c.melody, 0.03, np.stack((sig * env * 0.30, sig * env * 0.30), axis=-1))
    notes = [("G5", 0.08), ("E5", 0.09), ("C5", 0.11), ("G4", 0.30)]
    c.add_sequence("melody", notes, start_sec=0.0, step_unit=1.0, wave="chip", vol=0.15, gate=0.95)
    return c.render(is_loop=False, delay_sec=0.0, delay_wet=0.0, reverb_wet=0.22, sidechain_depth=0.0)


TRACK_BUILDERS = {
    "title": _build_title_track,
    "menu": _build_menu_track,
    "hub": _build_hub_track,
    "game": _build_game_track,
    "adventure": _build_adventure_track,
    "ghost_hunt": _build_ghost_hunt_track,
    "shop": _build_shop_track,
    "boutique": _build_boutique_track,
    "pass": _build_pass_track,
    "creative": _build_creative_track,
    "victory": _build_victory_jingle,
    "defeat": _build_defeat_jingle,
    "success": _build_success_jingle,
    "death": _build_death_jingle,
}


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
    if not _HAS_NUMPY:
        # Secours minimal silencieux si NumPy absent
        data = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36, b"WAVE", b"fmt ", 16, 1, 2, SAMPLE_RATE, SAMPLE_RATE * 4, 4, 16, b"data", 0)
        return data
    builder = TRACK_BUILDERS.get(track, _build_menu_track)
    data = _stereo_to_wav_bytes(builder())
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
    if _WEB_RUNTIME or _WORKER_STARTED:
        return
    _WORKER_STARTED = True
    try:
        threading.Thread(target=_music_worker, daemon=True).start()
    except RuntimeError:
        # wasm / environnements sans threads
        _WORKER_STARTED = False


def request_track_async(track, priority=False):
    """Demande la génération / le chargement d'une piste sans bloquer."""
    if peek_track_wav(track) is not None:
        return
    if _WEB_RUNTIME:
        # Sur le web : génération à la demande (pas de worker thread)
        return
    _ensure_worker()
    with _CACHE_LOCK:
        if track in _WAV_CACHE or track in _IN_FLIGHT:
            return
        _IN_FLIGHT.add(track)
    with _WORKER_COND:
        if track not in _WORKER_QUEUE:
            if priority:
                _WORKER_QUEUE.insert(0, track)
            else:
                _WORKER_QUEUE.append(track)
            _WORKER_COND.notify()


def preload_tracks(*tracks):
    """Pré-génère les pistes (synchrone)."""
    for track in tracks:
        get_track_wav_bytes(track)


ALL_TRACKS = (
    "title", "menu", "hub", "shop", "boutique", "pass",
    "creative", "game", "adventure", "ghost_hunt",
    "victory", "defeat", "success", "death",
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
    "ghost_hunt": "Fantôme",
    "victory": "Victoire",
    "defeat": "Défaite",
    "success": "Succès",
    "death": "Mort",
}


def preload_tracks_async(*tracks):
    """Pré-génère les pistes en arrière-plan (priorité au titre, menu et partie)."""
    if not tracks:
        tracks = (
            "title", "menu", "game", "hub", "shop", "boutique", "pass",
            "creative", "adventure", "ghost_hunt",
            "success", "death", "victory", "defeat",
        )
    for track in tracks:
        request_track_async(track)


def _get_sound(track):
    if track not in _SOUND_CACHE:
        wav = get_track_wav_bytes(track)
        _SOUND_CACHE[track] = pygame.mixer.Sound(file=io.BytesIO(wav))
    return _SOUND_CACHE[track]


class MusicManager:
    """Musiques de fond stéréo avec fondu doux + jingles + effets sonores."""

    FILE_CANDIDATES = {
        "title": ["music_title.ogg", "music_title.mp3", "music_title.wav"],
        "menu": ["music_menu.ogg", "music_menu.mp3", "music_menu.wav"],
        "hub": ["music_hub.ogg", "music_hub.mp3", "music_hub.wav"],
        "game": ["music_game.ogg", "music_game.mp3", "music_game.wav",
                 "pacman_music.mp3", "pacman_music.ogg", "pacman_music.wav"],
        "adventure": ["music_adventure.ogg", "music_adventure.mp3", "music_adventure.wav"],
        "ghost_hunt": ["music_ghost_hunt.ogg", "music_ghost_hunt.mp3", "music_ghost_hunt.wav"],
        "shop": ["music_shop.ogg", "music_shop.mp3", "music_shop.wav"],
        "boutique": ["music_boutique.ogg", "music_boutique.mp3", "music_boutique.wav"],
        "pass": ["music_pass.ogg", "music_pass.mp3", "music_pass.wav"],
        "creative": ["music_creative.ogg", "music_creative.mp3", "music_creative.wav"],
    }

    def __init__(self, volume=0.48, sfx_volume=0.6):
        self._current = None
        self._volume = max(0.0, min(1.0, float(volume)))
        self._jingle_playing = False
        self._last_won = False
        self._last_game_over = False
        self._wav_bio = None
        self._sfx = get_sfx_manager()
        self._sfx.set_volume(sfx_volume)
        try:
            if hasattr(pygame, "mixer"):
                pygame.mixer.music.set_volume(self._volume)
        except Exception:
            pass

    @property
    def current_track(self):
        return self._current

    def is_playing(self):
        try:
            if not hasattr(pygame, "mixer"):
                return False
            return pygame.mixer.music.get_busy()
        except Exception:
            return False

    def set_volume(self, volume):
        self._volume = max(0.0, min(1.0, float(volume)))
        try:
            if hasattr(pygame, "mixer"):
                pygame.mixer.music.set_volume(self._volume)
        except Exception:
            pass

    def set_sfx_volume(self, volume):
        self._sfx.set_volume(volume)

    def _load_file(self, path):
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(self._volume)
        pygame.mixer.music.play(-1, fade_ms=260)
        return True

    def _load_generated(self, track):
        wav = peek_track_wav(track)
        if wav is None:
            return False
        bio = io.BytesIO(wav)
        self._wav_bio = bio
        pygame.mixer.music.load(bio, namehint="loop.wav")
        pygame.mixer.music.set_volume(self._volume)
        pygame.mixer.music.play(-1, fade_ms=260)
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
            request_track_async(track, priority=True)
            return False
        try:
            self._jingle_playing = False
            bio = io.BytesIO(wav)
            self._wav_bio = bio
            pygame.mixer.music.load(bio, namehint="loop.wav")
            pygame.mixer.music.set_volume(self._volume)
            pygame.mixer.music.play(-1, fade_ms=260)
            self._current = track
            return True
        except pygame.error:
            self._current = None
            return False

    def play_jingle(self, track):
        """Jingle court (victoire / défaite / succès), une seule fois (coupe la musique)."""
        wav = peek_track_wav(track)
        if wav is None:
            request_track_async(track, priority=True)
            return False
        self.stop()
        try:
            sound = pygame.mixer.Sound(file=io.BytesIO(wav))
            _SOUND_CACHE[track] = sound
            sound.set_volume(max(self._volume, self._sfx.volume * 0.85))
            sound.play()
            self._current = track
            self._jingle_playing = True
            return True
        except pygame.error:
            self._current = None
            self._jingle_playing = False
            return False

    def play_sfx(self, track, volume=None, min_interval_ms=0):
        """Effet court sans couper la musique de fond (SFX synthétisés + jingles)."""
        if self._sfx.has(track):
            return self._sfx.play(track, volume=volume, min_interval_ms=min_interval_ms)
        try:
            if peek_track_wav(track) is None:
                get_track_wav_bytes(track)
            sound = _get_sound(track)
            vol = self._sfx.volume if volume is None else max(0.0, min(1.0, float(volume)))
            if vol <= 0.001:
                return False
            sound.set_volume(vol * 0.92)
            sound.play()
            return True
        except (pygame.error, ValueError, TypeError, KeyError):
            return False

    def play_pellet(self, volume=None):
        return self._sfx.play_pellet(volume=volume)

    def play_ghost_eat(self, volume=None):
        return self._sfx.play_ghost_eat(volume=volume)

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
    "daily_reward_menu", "streak_menu", "settings_menu", "daily_quests_menu",
    "perso_menu", "skin_menu",
    "ranked_menu", "ranked_result_menu",
    "play_mode_menu",
    "local_concours_search",
    "skill_tree_menu", "survie_skill_tree_menu", "equipement_skill_tree_menu",
    "secret_skill_tree_menu",
})

PASS_STATES = frozenset({
    "passe_menu", "passe_plus_menu", "star_upgrade_menu",
})

CREATIVE_STATES = frozenset({
    "creative_menu", "creative_editor", "sprite_page", "sprite_detail_page",
    "world_stats_page", "player_stats_page", "ghost_movement_page", "ghost_path_page",
    "creative_save_name", "creative_partie_page", "creative_edit_select_page",
    "creative_download_page", "creative_play_map_page",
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
    if current_state == "ghost_mode":
        music.play("ghost_hunt")
        music._last_won = False
        music._last_game_over = False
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
        music.play("adventure" if is_adventure_mode else "game")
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
