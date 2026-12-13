"""Moteur d'effets sonores stéréo 44.1 kHz (synthèse DSP locale haute qualité)."""
import math
import time

import pygame

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:
    np = None
    _HAS_NUMPY = False

SFX_RATE = 44100


def _stereo_pan(mono, pan=0.0):
    """Panoramique loi puissance constante (-1.0 gauche, +1.0 droite)."""
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * (math.pi * 0.25)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack((left, right), axis=-1)


def _fft_bandpass(sig, low_hz=None, high_hz=None, sr=SFX_RATE):
    """Filtre passe-bande / passe-haut / passe-bas doux par FFT."""
    n = len(sig)
    if n < 8:
        return sig
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    gain = np.ones_like(freqs)
    if low_hz is not None and low_hz > 0:
        gain *= 1.0 / np.sqrt(1.0 + (low_hz / np.maximum(freqs, 1.0)) ** 4)
    if high_hz is not None and high_hz > 0:
        gain *= 1.0 / np.sqrt(1.0 + (freqs / high_hz) ** 4)
    return np.fft.irfft(spec * gain, n=n)


def _add_short_reverb(stereo, wet=0.22):
    """Courte réverbe stéréo cristalline pour donner de l'espace aux SFX."""
    n = stereo.shape[0]
    pad = int(SFX_RATE * 0.14)
    out = np.zeros((n + pad, 2), dtype=np.float64)
    out[:n] = stereo
    taps = (
        (int(SFX_RATE * 0.017), 0.36, 0, 1),
        (int(SFX_RATE * 0.029), 0.28, 1, 0),
        (int(SFX_RATE * 0.047), 0.20, 0, 0),
        (int(SFX_RATE * 0.071), 0.14, 1, 1),
        (int(SFX_RATE * 0.103), 0.09, 0, 1),
    )
    for d, g, src_ch, dst_ch in taps:
        if d < n + pad:
            seg = stereo[:, src_ch]
            end = min(n + pad, d + len(seg))
            out[d:end, dst_ch] += seg[:end - d] * (g * wet)
    return out


def _finalize_sfx(stereo, peak_target=0.88):
    """Limiteur doux + fondu anti-clic -> bytes PCM int16 stéréo."""
    if stereo.ndim == 1:
        stereo = np.stack((stereo, stereo), axis=-1)
    n = stereo.shape[0]
    if n > 16:
        fade_in = min(48, n // 8)
        fade_out = min(180, n // 5)
        stereo[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
        stereo[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    peak = float(np.max(np.abs(stereo))) if n else 0.0
    if peak > 1e-6:
        stereo = stereo / max(peak, 0.001)
        # Saturation douce musicale
        stereo = np.tanh(stereo * 1.25) / math.tanh(1.25)
        stereo *= peak_target
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    return pcm.tobytes()


def _fm_chime(freq, dur, mod_ratio=2.0, mod_index=2.2, decay=9.0, pan=0.0, vol=0.55):
    """Cloche / carillon FM clair et brillant."""
    n = max(1, int(SFX_RATE * dur))
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    env = (1.0 - np.exp(-t * 320.0)) * np.exp(-t * decay)
    mod_env = np.exp(-t * (decay * 1.8))
    mod = mod_index * mod_env * np.sin(2.0 * math.pi * freq * mod_ratio * t)
    car = np.sin(2.0 * math.pi * freq * t + mod)
    car += 0.22 * np.sin(2.0 * math.pi * freq * 2.0 * t) * np.exp(-t * (decay * 1.4))
    return _stereo_pan(car * env * vol, pan)


def _sweep_tone(f0, f1, dur, wave="sine", exp_curve=True, decay=8.0, pan=0.0, vol=0.6):
    """Glissando de fréquence propre (phase intégrée sans artefacts)."""
    n = max(1, int(SFX_RATE * dur))
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    u = t / max(dur, 1e-6)
    if exp_curve and f0 > 0 and f1 > 0:
        freqs = f0 * ((f1 / f0) ** u)
    else:
        freqs = f0 + (f1 - f0) * u
    phase = 2.0 * math.pi * np.cumsum(freqs) / SFX_RATE
    if wave == "tri":
        sig = (2.0 / math.pi) * np.arcsin(np.sin(phase))
    elif wave == "rich":
        sig = np.sin(phase) + 0.42 * np.sin(2.0 * phase) + 0.18 * np.sin(3.0 * phase)
    elif wave == "square":
        sig = np.sin(phase) + 0.33 * np.sin(3.0 * phase) + 0.20 * np.sin(5.0 * phase)
    else:
        sig = np.sin(phase)
    env = (1.0 - np.exp(-t * 400.0)) * np.exp(-t * decay)
    return _stereo_pan(sig * env * vol, pan)


def _place_layer(canvas, offset_sec, layer):
    start = max(0, int(SFX_RATE * offset_sec))
    end = start + layer.shape[0]
    if end > canvas.shape[0]:
        grown = np.zeros((end, 2), dtype=np.float64)
        grown[:canvas.shape[0]] = canvas
        canvas = grown
    canvas[start:end] += layer
    return canvas


# ——— Générateurs des effets sonores ———

def _sfx_pellet(high=True):
    """Pastille mangée — pop cristallin alterné (waka moderne doux et addictif)."""
    dur = 0.068
    f0, f1 = (540.0, 740.0) if high else (430.0, 580.0)
    pan = 0.12 if high else -0.12
    body = _sweep_tone(f0, f1, dur, wave="sine", decay=34.0, pan=pan, vol=0.55)
    spark = _fm_chime(f1 * 1.5, dur * 0.9, mod_ratio=2.0, mod_index=0.9, decay=52.0, pan=-pan, vol=0.22)
    out = _place_layer(body, 0.0, spark)
    return _finalize_sfx(out, peak_target=0.58)


def _sfx_orbe_blast():
    """Super Orbe / Pacgomme — décharge électrique + explosion lumineuse."""
    rng = np.random.default_rng(101)
    dur = 0.44
    n = int(SFX_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    sub = _sweep_tone(155.0, 44.0, 0.28, wave="sine", decay=9.5, pan=0.0, vol=0.85)
    zap = _sweep_tone(1320.0, 330.0, 0.22, wave="rich", decay=14.0, pan=-0.18, vol=0.45)
    noise = _fft_bandpass(rng.standard_normal(n), low_hz=900, high_hz=6800)
    noise_env = (1.0 - np.exp(-t * 280.0)) * np.exp(-t * 11.0)
    crackle = _stereo_pan(noise * noise_env * 0.35, 0.15)
    out = np.zeros((n, 2), dtype=np.float64)
    out = _place_layer(out, 0.0, sub)
    out = _place_layer(out, 0.0, zap)
    out = _place_layer(out, 0.0, crackle)
    for idx, freq in enumerate((659.25, 987.77, 1318.51)):
        ch = _fm_chime(freq, 0.34, mod_ratio=2.0, mod_index=1.8, decay=10.5, pan=-0.35 + 0.35 * idx, vol=0.30)
        out = _place_layer(out, 0.02 * idx, ch)
    out = _add_short_reverb(out, wet=0.28)
    return _finalize_sfx(out, peak_target=0.88)


def _sfx_ghost_eat(combo=1):
    """Fantôme mangé — chomp énergique + carillon ascendant selon le combo."""
    roots = (523.25, 659.25, 783.99, 1046.50)
    root = roots[max(0, min(len(roots) - 1, combo - 1))]
    chomp = _sweep_tone(root * 0.45, root * 1.45, 0.13, wave="rich", decay=14.0, pan=0.0, vol=0.65)
    punch = _sweep_tone(190.0, 62.0, 0.10, wave="sine", decay=22.0, pan=0.0, vol=0.55)
    ch1 = _fm_chime(root, 0.24, mod_ratio=2.0, mod_index=2.0, decay=11.0, pan=-0.25, vol=0.45)
    ch2 = _fm_chime(root * 1.5, 0.26, mod_ratio=2.0, mod_index=1.6, decay=10.0, pan=0.25, vol=0.42)
    out = np.zeros((int(SFX_RATE * 0.32), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, punch)
    out = _place_layer(out, 0.0, chomp)
    out = _place_layer(out, 0.045, ch1)
    out = _place_layer(out, 0.095, ch2)
    out = _add_short_reverb(out, wet=0.24)
    return _finalize_sfx(out, peak_target=0.86)


def _sfx_critique():
    """Coup critique arc-en-ciel — cascade prismatique scintillante."""
    notes = (1046.50, 1318.51, 1567.98, 1975.53, 2093.00)
    out = np.zeros((int(SFX_RATE * 0.42), 2), dtype=np.float64)
    for i, f in enumerate(notes):
        pan = -0.45 + 0.22 * i
        ch = _fm_chime(f, 0.26, mod_ratio=3.0, mod_index=1.6, decay=12.5, pan=pan, vol=0.38)
        out = _place_layer(out, i * 0.038, ch)
    out = _add_short_reverb(out, wet=0.34)
    return _finalize_sfx(out, peak_target=0.82)


def _sfx_extra_life():
    """1-UP / vie supplémentaire — arpège arcade mythique et lumineux."""
    notes = (659.25, 783.99, 1318.51, 1046.50, 1174.66, 1567.98)
    out = np.zeros((int(SFX_RATE * 0.62), 2), dtype=np.float64)
    for i, f in enumerate(notes):
        pan = -0.3 + 0.12 * i
        ch = _fm_chime(f, 0.22, mod_ratio=2.0, mod_index=1.4, decay=10.5, pan=pan, vol=0.45)
        body = _sweep_tone(f, f * 1.003, 0.14, wave="tri", decay=14.0, pan=-pan * 0.5, vol=0.25)
        out = _place_layer(out, i * 0.072, ch)
        out = _place_layer(out, i * 0.072, body)
    out = _add_short_reverb(out, wet=0.28)
    return _finalize_sfx(out, peak_target=0.86)


def _sfx_portal_appear():
    """Apparition du portail — accord dimensionnel mystique."""
    notes = (493.88, 659.25, 830.61, 987.77, 1479.98)
    out = np.zeros((int(SFX_RATE * 0.56), 2), dtype=np.float64)
    whoosh = _sweep_tone(220.0, 880.0, 0.36, wave="sine", decay=5.5, pan=0.0, vol=0.26)
    out = _place_layer(out, 0.0, whoosh)
    for i, f in enumerate(notes):
        pan = -0.5 + 0.25 * i
        ch = _fm_chime(f, 0.42, mod_ratio=2.5, mod_index=1.8, decay=6.5, pan=pan, vol=0.30)
        out = _place_layer(out, i * 0.045, ch)
    out = _add_short_reverb(out, wet=0.38)
    return _finalize_sfx(out, peak_target=0.84)


def _sfx_portal_enter():
    """Téléportation / entrée dans un portail — warp fluide sci-fi."""
    w1 = _sweep_tone(260.0, 1280.0, 0.15, wave="rich", decay=9.0, pan=-0.25, vol=0.52)
    w2 = _sweep_tone(1280.0, 520.0, 0.18, wave="sine", decay=11.0, pan=0.25, vol=0.45)
    spark = _fm_chime(1318.51, 0.22, mod_ratio=2.0, mod_index=1.5, decay=13.0, pan=0.0, vol=0.32)
    out = np.zeros((int(SFX_RATE * 0.32), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, w1)
    out = _place_layer(out, 0.09, w2)
    out = _place_layer(out, 0.08, spark)
    out = _add_short_reverb(out, wet=0.30)
    return _finalize_sfx(out, peak_target=0.84)


def _sfx_level_up():
    """Passage au niveau suivant — fanfare montante héroïque."""
    seq = ((523.25, 0.0), (659.25, 0.085), (783.99, 0.17), (1046.50, 0.255), (1318.51, 0.255))
    out = np.zeros((int(SFX_RATE * 0.68), 2), dtype=np.float64)
    for idx, (f, off) in enumerate(seq):
        dur = 0.42 if off >= 0.25 else 0.18
        pan = -0.35 + 0.18 * idx
        ch = _fm_chime(f, dur, mod_ratio=2.0, mod_index=1.7, decay=6.5 if dur > 0.3 else 13.0, pan=pan, vol=0.44)
        out = _place_layer(out, off, ch)
    out = _add_short_reverb(out, wet=0.34)
    return _finalize_sfx(out, peak_target=0.88)


def _sfx_explosion():
    """Explosion (gadget explosion / bombe) — impact grave profond + grondement."""
    rng = np.random.default_rng(202)
    dur = 0.56
    n = int(SFX_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    sub = _sweep_tone(125.0, 28.0, 0.46, wave="sine", decay=5.8, pan=0.0, vol=1.0)
    raw = rng.standard_normal(n)
    low_noise = _fft_bandpass(raw, low_hz=45, high_hz=680) * np.exp(-t * 5.2)
    mid_noise = _fft_bandpass(rng.standard_normal(n), low_hz=700, high_hz=4200) * np.exp(-t * 9.5)
    out = np.zeros((n, 2), dtype=np.float64)
    out = _place_layer(out, 0.0, sub)
    out += _stereo_pan(low_noise * 0.72, -0.08)
    out += _stereo_pan(mid_noise * 0.48, 0.16)
    out = _add_short_reverb(out, wet=0.22)
    return _finalize_sfx(out, peak_target=0.92)


def _sfx_laser_shot():
    """Gadget Tir — rayon laser nerveux et précis."""
    z1 = _sweep_tone(2100.0, 240.0, 0.16, wave="rich", decay=15.0, pan=-0.12, vol=0.68)
    z2 = _sweep_tone(1400.0, 180.0, 0.13, wave="square", decay=19.0, pan=0.14, vol=0.35)
    out = _place_layer(z1, 0.0, z2)
    out = _add_short_reverb(out, wet=0.18)
    return _finalize_sfx(out, peak_target=0.84)


def _sfx_fire_whoosh():
    """Gadget Feu / Lave — souffle enflammé chaleureux."""
    rng = np.random.default_rng(303)
    dur = 0.36
    n = int(SFX_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    env = np.sin(math.pi * np.clip(t / dur, 0.0, 1.0)) ** 0.7 * np.exp(-t * 2.5)
    low = _fft_bandpass(rng.standard_normal(n), low_hz=120, high_hz=950)
    hi = _fft_bandpass(rng.standard_normal(n), low_hz=1400, high_hz=5200)
    out = _stereo_pan(low * env * 0.65, -0.15) + _stereo_pan(hi * env * 0.35, 0.20)
    out = _place_layer(out, 0.0, _sweep_tone(110.0, 260.0, 0.22, wave="sine", decay=10.0, vol=0.30))
    return _finalize_sfx(out, peak_target=0.82)


def _sfx_trap_place():
    """Pose d'un piège — clic mécanique net."""
    c1 = _sweep_tone(780.0, 320.0, 0.055, wave="tri", decay=45.0, pan=-0.1, vol=0.58)
    c2 = _fm_chime(1120.0, 0.09, mod_ratio=2.7, mod_index=2.2, decay=36.0, pan=0.1, vol=0.36)
    out = _place_layer(c1, 0.0, c2)
    return _finalize_sfx(out, peak_target=0.76)


def _sfx_trap_snap():
    """Déclenchement d'un piège sur un fantôme — mâchoire métallique."""
    rng = np.random.default_rng(404)
    n = int(SFX_RATE * 0.16)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    snap = _fft_bandpass(rng.standard_normal(n), low_hz=1200, high_hz=7200) * np.exp(-t * 38.0)
    clang = _fm_chime(620.0, 0.18, mod_ratio=2.41, mod_index=3.2, decay=18.0, pan=0.0, vol=0.52)
    thud = _sweep_tone(260.0, 75.0, 0.09, wave="sine", decay=26.0, vol=0.55)
    out = _place_layer(clang, 0.0, thud)
    out = _place_layer(out, 0.0, _stereo_pan(snap * 0.55, 0.08))
    return _finalize_sfx(out, peak_target=0.84)


def _sfx_wall_place():
    """Pose d'un mur — impact solide pierre/cristal."""
    thud = _sweep_tone(180.0, 62.0, 0.12, wave="sine", decay=22.0, pan=0.0, vol=0.78)
    ping = _fm_chime(392.0, 0.13, mod_ratio=1.5, mod_index=1.2, decay=24.0, pan=0.0, vol=0.30)
    out = _place_layer(thud, 0.0, ping)
    return _finalize_sfx(out, peak_target=0.80)


def _sfx_vision_x():
    """Vision X — ping sonar cristallin + balayage."""
    p1 = _fm_chime(1174.66, 0.34, mod_ratio=2.0, mod_index=1.5, decay=8.5, pan=-0.2, vol=0.48)
    p2 = _fm_chime(1760.00, 0.32, mod_ratio=2.0, mod_index=1.2, decay=9.0, pan=0.25, vol=0.36)
    sw = _sweep_tone(440.0, 1320.0, 0.24, wave="sine", decay=9.0, pan=0.0, vol=0.25)
    out = np.zeros((int(SFX_RATE * 0.42), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, sw)
    out = _place_layer(out, 0.02, p1)
    out = _place_layer(out, 0.09, p2)
    out = _add_short_reverb(out, wet=0.34)
    return _finalize_sfx(out, peak_target=0.82)


def _sfx_ghost_death_instant():
    """Gadget Mort — coup sombre instantané."""
    s1 = _sweep_tone(520.0, 72.0, 0.28, wave="rich", decay=8.5, pan=0.0, vol=0.75)
    s2 = _sweep_tone(140.0, 38.0, 0.30, wave="sine", decay=7.5, pan=0.0, vol=0.85)
    out = _place_layer(s1, 0.0, s2)
    out = _add_short_reverb(out, wet=0.24)
    return _finalize_sfx(out, peak_target=0.88)


def _sfx_bomb_arm():
    """Bombe téléguidée armée — double bip tactique."""
    b1 = _fm_chime(880.0, 0.08, mod_ratio=2.0, mod_index=1.0, decay=28.0, pan=-0.12, vol=0.52)
    b2 = _fm_chime(1174.66, 0.11, mod_ratio=2.0, mod_index=1.2, decay=20.0, pan=0.12, vol=0.58)
    out = np.zeros((int(SFX_RATE * 0.22), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, b1)
    out = _place_layer(out, 0.085, b2)
    return _finalize_sfx(out, peak_target=0.80)


def _sfx_indigestion():
    """Indigestion — glouglou descendant comique."""
    dur = 0.34
    n = int(SFX_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    freqs = (360.0 - 180.0 * (t / dur)) + 55.0 * np.sin(2.0 * math.pi * 16.0 * t)
    phase = 2.0 * math.pi * np.cumsum(freqs) / SFX_RATE
    env = (1.0 - np.exp(-t * 160.0)) * np.exp(-t * 6.5)
    sig = (np.sin(phase) + 0.3 * np.sin(2.0 * phase)) * env * 0.65
    return _finalize_sfx(_stereo_pan(sig, 0.0), peak_target=0.78)


def _sfx_skin_dodge():
    """Esquive grâce à un skin — léger shimmer fluide."""
    sw = _sweep_tone(580.0, 1180.0, 0.16, wave="sine", decay=14.0, pan=0.15, vol=0.45)
    ch = _fm_chime(1318.51, 0.16, mod_ratio=2.0, mod_index=1.0, decay=18.0, pan=-0.15, vol=0.30)
    return _finalize_sfx(_place_layer(sw, 0.02, ch), peak_target=0.72)


def _sfx_ui_click():
    """Clic bouton interface — tactile, discret et premium."""
    pop = _sweep_tone(920.0, 560.0, 0.032, wave="sine", decay=85.0, pan=0.0, vol=0.55)
    tick = _fm_chime(1760.0, 0.028, mod_ratio=2.0, mod_index=0.8, decay=110.0, pan=0.05, vol=0.22)
    return _finalize_sfx(_place_layer(pop, 0.0, tick), peak_target=0.50)


def _sfx_ui_back():
    """Bouton Retour — doux glissando descendant."""
    pop = _sweep_tone(640.0, 390.0, 0.052, wave="sine", decay=48.0, pan=-0.06, vol=0.50)
    return _finalize_sfx(pop, peak_target=0.52)


def _sfx_ui_buy():
    """Achat réussi — double tintement doré cristallin."""
    c1 = _fm_chime(987.77, 0.18, mod_ratio=2.0, mod_index=1.8, decay=14.0, pan=-0.22, vol=0.48)
    c2 = _fm_chime(1318.51, 0.28, mod_ratio=2.0, mod_index=1.6, decay=9.5, pan=0.22, vol=0.54)
    c3 = _fm_chime(1975.53, 0.24, mod_ratio=3.0, mod_index=1.0, decay=12.0, pan=0.0, vol=0.24)
    out = np.zeros((int(SFX_RATE * 0.36), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, c1)
    out = _place_layer(out, 0.075, c2)
    out = _place_layer(out, 0.085, c3)
    out = _add_short_reverb(out, wet=0.28)
    return _finalize_sfx(out, peak_target=0.82)


def _sfx_ui_error():
    """Action impossible / fonds insuffisants — double note grave douce."""
    b1 = _sweep_tone(210.0, 180.0, 0.085, wave="tri", decay=18.0, pan=-0.08, vol=0.52)
    b2 = _sweep_tone(175.0, 138.0, 0.11, wave="tri", decay=16.0, pan=0.08, vol=0.52)
    out = np.zeros((int(SFX_RATE * 0.21), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, b1)
    out = _place_layer(out, 0.085, b2)
    return _finalize_sfx(out, peak_target=0.68)


def _sfx_ui_equip():
    """Équipement d'un skin / objet / pouvoir — verrouillage cristallin."""
    c1 = _fm_chime(659.25, 0.10, mod_ratio=2.0, mod_index=1.3, decay=24.0, pan=-0.15, vol=0.45)
    c2 = _fm_chime(987.77, 0.16, mod_ratio=2.0, mod_index=1.4, decay=16.0, pan=0.15, vol=0.50)
    out = np.zeros((int(SFX_RATE * 0.22), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, c1)
    out = _place_layer(out, 0.055, c2)
    return _finalize_sfx(out, peak_target=0.74)


def _sfx_reward_chest():
    """Récompense / Coffre / Starr / Passe — cascade lumineuse magique."""
    notes = (523.25, 659.25, 783.99, 987.77, 1174.66, 1567.98)
    out = np.zeros((int(SFX_RATE * 0.72), 2), dtype=np.float64)
    for i, f in enumerate(notes):
        pan = -0.5 + 0.2 * i
        ch = _fm_chime(f, 0.42, mod_ratio=2.0, mod_index=1.7, decay=6.5, pan=pan, vol=0.38)
        out = _place_layer(out, i * 0.052, ch)
    out = _add_short_reverb(out, wet=0.36)
    return _finalize_sfx(out, peak_target=0.88)


def _sfx_game_start():
    """Début de partie — signal d'envol arcade moderne."""
    seq = ((523.25, 0.0, 0.12), (659.25, 0.10, 0.12), (783.99, 0.20, 0.14), (1046.50, 0.30, 0.34))
    out = np.zeros((int(SFX_RATE * 0.66), 2), dtype=np.float64)
    for idx, (f, off, dur) in enumerate(seq):
        pan = -0.25 + 0.16 * idx
        ch = _fm_chime(f, dur, mod_ratio=2.0, mod_index=1.6, decay=9.0 if idx == 3 else 18.0, pan=pan, vol=0.45)
        out = _place_layer(out, off, ch)
    out = _add_short_reverb(out, wet=0.28)
    return _finalize_sfx(out, peak_target=0.82)


def _sfx_lava_warning():
    """Arène classée — alerte zone avant chute dans la lave."""
    b1 = _fm_chime(698.46, 0.10, mod_ratio=1.5, mod_index=1.4, decay=22.0, pan=-0.2, vol=0.45)
    b2 = _fm_chime(987.77, 0.12, mod_ratio=1.5, mod_index=1.4, decay=18.0, pan=0.2, vol=0.48)
    out = np.zeros((int(SFX_RATE * 0.24), 2), dtype=np.float64)
    out = _place_layer(out, 0.0, b1)
    out = _place_layer(out, 0.095, b2)
    return _finalize_sfx(out, peak_target=0.76)


def _sfx_lava_fall():
    """Arène classée — effondrement du sol dans la lave."""
    rng = np.random.default_rng(505)
    dur = 0.44
    n = int(SFX_RATE * dur)
    t = np.arange(n, dtype=np.float64) / SFX_RATE
    sub = _sweep_tone(105.0, 32.0, 0.38, wave="sine", decay=6.5, pan=0.0, vol=0.85)
    rumble = _fft_bandpass(rng.standard_normal(n), low_hz=40, high_hz=420) * np.exp(-t * 5.8)
    out = _place_layer(sub, 0.0, _stereo_pan(rumble * 0.65, 0.0))
    return _finalize_sfx(out, peak_target=0.86)


def _sfx_arena_ko():
    """Élimination d'un combattant dans l'arène."""
    hit = _sweep_tone(340.0, 68.0, 0.24, wave="rich", decay=10.0, pan=0.0, vol=0.68)
    return _finalize_sfx(_add_short_reverb(hit, wet=0.20), peak_target=0.82)


SFX_BUILDERS = {
    "pellet_a": lambda: _sfx_pellet(True),
    "pellet_b": lambda: _sfx_pellet(False),
    "orbe_blast": _sfx_orbe_blast,
    "ghost_eat_1": lambda: _sfx_ghost_eat(1),
    "ghost_eat_2": lambda: _sfx_ghost_eat(2),
    "ghost_eat_3": lambda: _sfx_ghost_eat(3),
    "ghost_eat_4": lambda: _sfx_ghost_eat(4),
    "critique": _sfx_critique,
    "extra_life": _sfx_extra_life,
    "portal_appear": _sfx_portal_appear,
    "portal_enter": _sfx_portal_enter,
    "level_up": _sfx_level_up,
    "explosion": _sfx_explosion,
    "laser_shot": _sfx_laser_shot,
    "fire_whoosh": _sfx_fire_whoosh,
    "trap_place": _sfx_trap_place,
    "trap_snap": _sfx_trap_snap,
    "wall_place": _sfx_wall_place,
    "vision_x": _sfx_vision_x,
    "ghost_death_instant": _sfx_ghost_death_instant,
    "bomb_arm": _sfx_bomb_arm,
    "indigestion": _sfx_indigestion,
    "skin_dodge": _sfx_skin_dodge,
    "ui_click": _sfx_ui_click,
    "ui_back": _sfx_ui_back,
    "ui_buy": _sfx_ui_buy,
    "ui_error": _sfx_ui_error,
    "ui_equip": _sfx_ui_equip,
    "reward_chest": _sfx_reward_chest,
    "game_start": _sfx_game_start,
    "lava_warning": _sfx_lava_warning,
    "lava_fall": _sfx_lava_fall,
    "arena_ko": _sfx_arena_ko,
}


class SoundFXManager:
    """Gestionnaire d'effets sonores avec mise en cache, anti-spam et combos."""

    def __init__(self, volume=0.6):
        self._volume = max(0.0, min(1.0, float(volume)))
        self._sounds = {}
        self._last_played = {}
        self._pellet_toggle = False
        self._ghost_combo = 0
        self._last_ghost_time = 0.0

    @property
    def volume(self):
        return self._volume

    def set_volume(self, volume):
        self._volume = max(0.0, min(1.0, float(volume)))

    def has(self, name):
        return name in SFX_BUILDERS

    def _get(self, name):
        sound = self._sounds.get(name)
        if sound is not None:
            return sound
        if not _HAS_NUMPY or name not in SFX_BUILDERS:
            return None
        try:
            if not hasattr(pygame, "mixer") or not pygame.mixer.get_init():
                return None
            raw = SFX_BUILDERS[name]()
            sound = pygame.mixer.Sound(buffer=raw)
            self._sounds[name] = sound
            return sound
        except Exception:
            return None

    def preload(self):
        """Pré-génère les effets les plus fréquents (très rapide avec NumPy)."""
        for name in (
            "pellet_a", "pellet_b", "orbe_blast", "ghost_eat_1", "ghost_eat_2",
            "ui_click", "ui_back", "ui_buy", "ui_error", "ui_equip",
            "explosion", "laser_shot", "portal_enter", "level_up",
        ):
            self._get(name)

    def play(self, name, volume=None, min_interval_ms=0):
        vol = self._volume if volume is None else max(0.0, min(1.0, float(volume)))
        if vol <= 0.001:
            return False
        now_ms = time.monotonic() * 1000.0
        if min_interval_ms > 0:
            prev = self._last_played.get(name, -1e9)
            if now_ms - prev < min_interval_ms:
                return False
        sound = self._get(name)
        if sound is None:
            return False
        self._last_played[name] = now_ms
        try:
            sound.set_volume(vol)
            sound.play()
            return True
        except pygame.error:
            return False

    def play_pellet(self, volume=None):
        """Alternance musicale douce entre deux hauteurs pour les pastilles."""
        now_ms = time.monotonic() * 1000.0
        prev = self._last_played.get("_pellet", -1e9)
        if now_ms - prev < 48:
            return False
        self._last_played["_pellet"] = now_ms
        self._pellet_toggle = not self._pellet_toggle
        name = "pellet_a" if self._pellet_toggle else "pellet_b"
        base_vol = self._volume if volume is None else max(0.0, min(1.0, float(volume)))
        return self.play(name, volume=base_vol * 0.72)

    def play_ghost_eat(self, volume=None):
        """Escalade harmonique du combo quand on mange plusieurs fantômes de suite."""
        now = time.monotonic()
        if now - self._last_ghost_time < 6.0:
            self._ghost_combo = min(4, self._ghost_combo + 1)
        else:
            self._ghost_combo = 1
        self._last_ghost_time = now
        return self.play(f"ghost_eat_{self._ghost_combo}", volume=volume, min_interval_ms=50)


_DEFAULT_SFX = SoundFXManager()


def get_sfx_manager():
    return _DEFAULT_SFX


def set_global_sfx_volume(volume):
    _DEFAULT_SFX.set_volume(volume)


def play_sfx(name, volume=None, min_interval_ms=0):
    return _DEFAULT_SFX.play(name, volume=volume, min_interval_ms=min_interval_ms)


def play_pellet_sfx(volume=None):
    return _DEFAULT_SFX.play_pellet(volume=volume)


def play_ghost_eat_sfx(volume=None):
    return _DEFAULT_SFX.play_ghost_eat(volume=volume)
