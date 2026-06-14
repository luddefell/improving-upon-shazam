from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import signal

from .audio import decode_audio, duration_seconds
from .metadata import parse_track_metadata

KEYS = ["C", "C#/Db", "D", "D#/Eb", "E", "F", "F#/Gb", "G", "G#/Ab", "A", "A#/Bb", "B"]


def analyze_track(path: Path) -> dict:
    metadata = parse_track_metadata(path)
    duration = duration_seconds(path)
    sample_rate, samples = decode_audio(path, max_seconds=90)
    if len(samples) == 0:
        return _empty_lens(path, duration)

    energy_curve = _energy_curve(samples)
    tempo = _estimate_tempo(samples, sample_rate)
    key = _estimate_key(samples, sample_rate)
    brightness = _spectral_brightness(samples, sample_rate)
    energy_mean = float(np.mean(np.abs(samples)))

    mood_tags = []
    if tempo and tempo >= 122:
        mood_tags.append("up-tempo")
    elif tempo and tempo <= 82:
        mood_tags.append("slow-burn")
    else:
        mood_tags.append("mid-tempo")
    mood_tags.append("bright" if brightness > 0.42 else "warm")
    mood_tags.append("high-energy" if energy_mean > 0.11 else "restrained")

    return {
        "track_name": path.stem,
        "artist": metadata["artist"],
        "title": metadata["title"],
        "display_title": metadata["display_title"],
        "duration_seconds": round(duration or (len(samples) / sample_rate), 2),
        "bpm_estimate": tempo,
        "key_estimate": key,
        "energy_curve": energy_curve,
        "mood_tags": mood_tags,
        "genre_tags": _genre_hints(tempo, brightness, energy_mean),
        "production_notes": [
            "Fingerprint baseline favors stable spectral peaks and exact recording matches.",
            "Energy and brightness are heuristic MVP features; MERT/MuQ embeddings are the research-grade upgrade.",
            "Use this lens as demo evidence, not a musicological final diagnosis.",
        ],
    }


def _empty_lens(path: Path, duration: float | None) -> dict:
    metadata = parse_track_metadata(path)
    return {
        "track_name": path.stem,
        "artist": metadata["artist"],
        "title": metadata["title"],
        "display_title": metadata["display_title"],
        "duration_seconds": duration,
        "bpm_estimate": None,
        "key_estimate": "unknown",
        "energy_curve": [],
        "mood_tags": ["unknown"],
        "genre_tags": [],
        "production_notes": ["Audio could not be decoded for analysis."],
    }


def _energy_curve(samples: np.ndarray, buckets: int = 16) -> list[float]:
    chunks = np.array_split(samples, buckets)
    rms = np.array([np.sqrt(np.mean(chunk**2)) if len(chunk) else 0.0 for chunk in chunks])
    if float(rms.max()) == 0.0:
        return [0.0 for _ in rms]
    return [round(float(value / rms.max()), 3) for value in rms]


def _estimate_tempo(samples: np.ndarray, sample_rate: int) -> int | None:
    frame = 1024
    hop = 512
    if len(samples) < frame * 4:
        return None
    frames = np.array([
        np.sqrt(np.mean(samples[i : i + frame] ** 2))
        for i in range(0, len(samples) - frame, hop)
    ])
    onset = np.maximum(0, np.diff(frames))
    if np.allclose(onset, 0):
        return None
    onset -= onset.mean()
    corr = signal.correlate(onset, onset, mode="full")
    corr = corr[len(corr) // 2 :]
    min_bpm, max_bpm = 60, 180
    min_lag = int((60 / max_bpm) * sample_rate / hop)
    max_lag = int((60 / min_bpm) * sample_rate / hop)
    if max_lag <= min_lag or max_lag >= len(corr):
        return None
    lag = int(np.argmax(corr[min_lag:max_lag]) + min_lag)
    bpm = 60 * sample_rate / (lag * hop)
    return int(round(bpm))


def _estimate_key(samples: np.ndarray, sample_rate: int) -> str:
    segment = samples[: sample_rate * 30]
    if len(segment) < sample_rate:
        return "unknown"
    frequencies, _, spec = signal.spectrogram(segment, fs=sample_rate, nperseg=4096, noverlap=2048)
    magnitudes = spec.mean(axis=1)
    chroma = np.zeros(12)
    for freq, mag in zip(frequencies, magnitudes):
        if 60 <= freq <= 2000 and mag > 0:
            midi = int(round(69 + 12 * np.log2(freq / 440.0)))
            chroma[midi % 12] += float(mag)
    if float(chroma.max()) == 0:
        return "unknown"
    return KEYS[int(np.argmax(chroma))]


def _spectral_brightness(samples: np.ndarray, sample_rate: int) -> float:
    frequencies, _, spec = signal.spectrogram(samples[: sample_rate * 45], fs=sample_rate, nperseg=2048)
    power = spec.mean(axis=1)
    total = float(power.sum())
    if total == 0:
        return 0.0
    bright = float(power[frequencies > 2500].sum() / total)
    return bright


def _genre_hints(tempo: int | None, brightness: float, energy: float) -> list[str]:
    tags = []
    if tempo and tempo > 118 and energy > 0.09:
        tags.append("pop/dance candidate")
    if tempo and tempo < 90:
        tags.append("ballad candidate")
    if brightness > 0.5:
        tags.append("bright mix")
    if not tags:
        tags.append("mainstream pop/rock candidate")
    return tags
