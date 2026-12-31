"""Pure-Python procedural sound synthesizer (zero external audio files needed)."""

from __future__ import annotations

import array
import math
import random
from typing import Dict, List, Optional

import pygame

SAMPLE_RATE = 22050


def _clamp(value: float, lo: float = -1.0, hi: float = 1.0) -> float:
    return lo if value < lo else hi if value > hi else value


def _make_sound(samples: List[float]) -> Optional[pygame.mixer.Sound]:
    if not pygame.mixer.get_init():
        return None
    buf = array.array("h")
    for s in samples:
        buf.append(int(_clamp(s) * 30000))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except pygame.error:
        return None


def _synth_tone(
    duration: float,
    freq_start: float,
    freq_end: Optional[float] = None,
    volume: float = 0.28,
    wave: str = "sine",
    attack: float = 0.01,
    release: float = 0.04,
) -> List[float]:
    if freq_end is None:
        freq_end = freq_start
    total = max(1, int(SAMPLE_RATE * duration))
    phase = 0.0
    out: List[float] = []
    for i in range(total):
        t = i / SAMPLE_RATE
        frac = i / total
        freq = freq_start + (freq_end - freq_start) * frac
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        if wave == "sine":
            val = math.sin(phase)
        elif wave == "square":
            val = 0.55 if math.sin(phase) >= 0 else -0.55
        elif wave == "saw":
            val = ((phase / math.pi) % 2.0) - 1.0
        elif wave == "triangle":
            val = (2.0 / math.pi) * math.asin(math.sin(phase))
        elif wave == "warm":
            val = (
                0.68 * math.sin(phase)
                + 0.22 * math.sin(phase * 2.0)
                + 0.10 * math.sin(phase * 3.0)
            )
        elif wave == "noise":
            val = random.uniform(-1.0, 1.0)
        else:
            val = math.sin(phase)

        env = 1.0
        if attack > 0 and t < attack:
            env = t / attack
        rem = duration - t
        if release > 0 and rem < release:
            env = min(env, max(0.0, rem / release))
        out.append(val * env * volume)
    return out


def _mix_layers(layers: List[tuple[float, List[float]]]) -> List[float]:
    total = max((int(offset * SAMPLE_RATE) + len(data) for offset, data in layers), default=1)
    out = [0.0] * total
    for offset, data in layers:
        start = int(offset * SAMPLE_RATE)
        for i, v in enumerate(data):
            if start + i < total:
                out[start + i] += v
    return [_clamp(v) for v in out]


def _concat(parts: List[List[float]]) -> List[float]:
    out: List[float] = []
    for p in parts:
        out.extend(p)
    return out


class SoundManager:
    """Generates and plays all procedural SFX and gentle Klezmer-inspired loop."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.available = False
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        self.music_sound: Optional[pygame.mixer.Sound] = None
        self.music_channel: Optional[pygame.mixer.Channel] = None
        self._init_mixer()

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(12)
            self.available = True
        except pygame.error:
            self.available = False
            return
        self._build_sounds()

    def _build_sounds(self) -> None:
        # Vehicle horns
        self._reg("horn_minivan", _mix_layers([
            (0.0, _synth_tone(0.16, 440, 440, 0.24, "warm", 0.015, 0.03)),
            (0.0, _synth_tone(0.16, 554, 554, 0.18, "warm", 0.015, 0.03)),
            (0.20, _synth_tone(0.20, 440, 440, 0.24, "warm", 0.015, 0.04)),
            (0.20, _synth_tone(0.20, 554, 554, 0.18, "warm", 0.015, 0.04)),
        ]))
        self._reg("horn_taxi", _mix_layers([
            (0.0, _synth_tone(0.14, 392, 398, 0.25, "saw", 0.01, 0.02)),
            (0.0, _synth_tone(0.14, 494, 502, 0.19, "warm", 0.01, 0.02)),
            (0.19, _synth_tone(0.24, 392, 395, 0.25, "saw", 0.01, 0.05)),
            (0.19, _synth_tone(0.24, 494, 498, 0.19, "warm", 0.01, 0.05)),
        ]))
        self._reg("horn_van", _mix_layers([
            (0.0, _synth_tone(0.32, 310, 306, 0.28, "saw", 0.02, 0.06)),
            (0.0, _synth_tone(0.32, 388, 385, 0.20, "warm", 0.02, 0.06)),
        ]))
        self._reg("horn_bus", _mix_layers([
            (0.0, _synth_tone(0.45, 196, 194, 0.34, "saw", 0.025, 0.08)),
            (0.0, _synth_tone(0.45, 246, 244, 0.28, "saw", 0.025, 0.08)),
            (0.0, _synth_tone(0.45, 294, 292, 0.15, "warm", 0.025, 0.08)),
        ]))
        self._reg("horn_ebike", _mix_layers([
            (0.0, _synth_tone(0.22, 1320, 1310, 0.20, "sine", 0.005, 0.12)),
            (0.0, _synth_tone(0.22, 2640, 2620, 0.10, "sine", 0.005, 0.10)),
            (0.14, _synth_tone(0.24, 1568, 1558, 0.18, "sine", 0.005, 0.14)),
        ]))
        # Megaphone warden call (comic filtered squawk)
        self._reg("horn_megaphone", _mix_layers([
            (0.0, _synth_tone(0.18, 620, 740, 0.22, "square", 0.01, 0.03)),
            (0.0, _synth_tone(0.18, 310, 370, 0.12, "noise", 0.01, 0.03)),
            (0.22, _synth_tone(0.22, 740, 560, 0.22, "square", 0.01, 0.05)),
        ]))
        self._reg("warden_alert", _mix_layers([
            (0.0, _synth_tone(0.11, 580, 780, 0.19, "triangle", 0.01, 0.02)),
            (0.13, _synth_tone(0.14, 780, 620, 0.20, "square", 0.01, 0.03)),
        ]))
        # Gameplay feedback
        self._reg("enter_car", _concat([
            _synth_tone(0.07, 170, 110, 0.24, "triangle", 0.005, 0.02),
            _synth_tone(0.09, 260, 180, 0.18, "warm", 0.005, 0.03),
        ]))
        self._reg("exit_car", _concat([
            _synth_tone(0.06, 230, 160, 0.18, "triangle", 0.005, 0.02),
            _synth_tone(0.07, 150, 95, 0.16, "warm", 0.005, 0.02),
        ]))
        self._reg("bump", _mix_layers([
            (0.0, _synth_tone(0.14, 150, 52, 0.30, "triangle", 0.004, 0.05)),
            (0.0, _synth_tone(0.09, 200, 100, 0.12, "noise", 0.002, 0.04)),
        ]))
        self._reg("curb_jolt", _synth_tone(0.10, 120, 65, 0.20, "triangle", 0.004, 0.04))
        self._reg("chair_drop", _mix_layers([
            (0.0, _synth_tone(0.11, 480, 190, 0.24, "square", 0.002, 0.04)),
            (0.09, _synth_tone(0.09, 340, 140, 0.20, "triangle", 0.002, 0.04)),
            (0.17, _synth_tone(0.07, 260, 110, 0.14, "noise", 0.002, 0.03)),
        ]))
        self._reg("ui_click", _synth_tone(0.06, 620, 740, 0.14, "sine", 0.004, 0.03))
        self._reg("pickup", _mix_layers([
            (0.0, _synth_tone(0.10, 523.25, 523.25, 0.22, "warm", 0.01, 0.03)),
            (0.08, _synth_tone(0.12, 659.25, 659.25, 0.22, "warm", 0.01, 0.04)),
            (0.16, _synth_tone(0.20, 783.99, 783.99, 0.24, "warm", 0.01, 0.08)),
        ]))
        self._reg("deliver", _mix_layers([
            (0.0, _synth_tone(0.11, 440, 440, 0.22, "warm", 0.01, 0.03)),
            (0.09, _synth_tone(0.11, 554.37, 554.37, 0.22, "warm", 0.01, 0.03)),
            (0.18, _synth_tone(0.12, 659.25, 659.25, 0.24, "warm", 0.01, 0.03)),
            (0.27, _synth_tone(0.32, 880, 880, 0.26, "warm", 0.01, 0.15)),
        ]))
        self._reg("mission_start", _mix_layers([
            (0.0, _synth_tone(0.10, 392, 392, 0.20, "warm", 0.01, 0.02)),
            (0.10, _synth_tone(0.10, 494, 494, 0.20, "warm", 0.01, 0.02)),
            (0.20, _synth_tone(0.24, 587.33, 587.33, 0.24, "warm", 0.01, 0.10)),
        ]))
        # Joyful Klezmer-flavored mission complete fanfare (D Freygish!)
        fanfare_notes = [293.66, 369.99, 392.0, 440.0, 587.33, 440.0, 587.33]
        fanfare_times = [0.0, 0.10, 0.20, 0.30, 0.42, 0.56, 0.68]
        fanfare_durs = [0.12, 0.12, 0.12, 0.14, 0.16, 0.12, 0.42]
        self._reg("mission_win", _mix_layers([
            (t, _synth_tone(d, n, n, 0.23, "warm", 0.01, 0.05))
            for t, d, n in zip(fanfare_times, fanfare_durs, fanfare_notes)
        ]))
        # Warm Shabbat siren (melodic horn fade, respectful & unmistakable)
        self._reg("shabbat_siren", _mix_layers([
            (0.0, _synth_tone(1.4, 240, 465, 0.18, "warm", 0.25, 0.25)),
            (0.0, _synth_tone(1.4, 480, 930, 0.06, "sine", 0.25, 0.25)),
        ]))
        # Polite hop sound when pedestrian steps aside
        self._reg("ped_hop", _synth_tone(0.11, 340, 520, 0.12, "sine", 0.006, 0.05))
        self._reg("ticket", _mix_layers([
            (0.0, _synth_tone(0.16, 392, 349, 0.20, "triangle", 0.01, 0.04)),
            (0.18, _synth_tone(0.24, 311, 293.66, 0.20, "triangle", 0.01, 0.08)),
        ]))
        self._reg("brake_chirp", _synth_tone(0.11, 920, 660, 0.06, "noise", 0.005, 0.05))
        # Gentle background Freygish neighborhood stroll loop (~6.4s)
        melody = [
            (0.0, 0.34, 293.66), (0.4, 0.34, 311.13), (0.8, 0.34, 369.99), (1.2, 0.34, 392.00),
            (1.6, 0.50, 440.00), (2.2, 0.25, 392.00), (2.5, 0.50, 369.99),
            (3.2, 0.34, 392.00), (3.6, 0.34, 369.99), (4.0, 0.34, 311.13), (4.4, 0.34, 293.66),
            (4.8, 0.45, 369.99), (5.3, 0.35, 311.13), (5.7, 0.58, 293.66),
        ]
        bass = [
            (0.0, 0.72, 146.83), (0.8, 0.72, 185.00), (1.6, 0.72, 220.00), (2.4, 0.72, 185.00),
            (3.2, 0.72, 196.00), (4.0, 0.72, 155.56), (4.8, 0.72, 146.83), (5.6, 0.72, 146.83),
        ]
        layers: List[tuple[float, List[float]]] = []
        for t, d, n in melody:
            layers.append((t, _synth_tone(d, n, n, 0.055, "warm", 0.03, 0.09)))
        for t, d, n in bass:
            layers.append((t, _synth_tone(d, n, n, 0.042, "triangle", 0.03, 0.14)))
        self.music_sound = _make_sound(_mix_layers(layers))

    def _reg(self, name: str, samples: List[float]) -> None:
        snd = _make_sound(samples)
        if snd is not None:
            self.sounds[name] = snd

    def start_music(self) -> None:
        if not self.available or not self.enabled or self.music_sound is None:
            return
        if self.music_channel is not None and self.music_channel.get_busy():
            return
        try:
            self.music_channel = self.music_sound.play(loops=-1)
            if self.music_channel is not None:
                self.music_channel.set_volume(0.35)
        except pygame.error:
            pass

    def stop_music(self) -> None:
        if self.music_channel is not None:
            try:
                self.music_channel.stop()
            except pygame.error:
                pass
            self.music_channel = None

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        if self.enabled:
            self.start_music()
        else:
            self.stop_music()
        return self.enabled

    def play(self, name: str, volume: float = 1.0) -> None:
        if not self.available or not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            ch = snd.play()
            if ch is not None:
                ch.set_volume(_clamp(volume, 0.0, 1.0))
        except pygame.error:
            pass
