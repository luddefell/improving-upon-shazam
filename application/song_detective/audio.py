from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.io import wavfile


def decode_audio(path: Path, sample_rate: int = 8_000, max_seconds: float | None = None) -> tuple[int, np.ndarray]:
    """Decode an audio file to mono float32 samples."""
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".wav":
        sr, data = wavfile.read(path)
    elif shutil.which("ffmpeg"):
        sr, data = _decode_with_ffmpeg(path, sample_rate, max_seconds)
    else:
        sr, data = _decode_with_afconvert(path, sample_rate)

    samples = _to_mono_float(data)
    if sr != sample_rate:
        samples = _resample_linear(samples, sr, sample_rate)
        sr = sample_rate
    if max_seconds:
        samples = samples[: int(max_seconds * sr)]
    return sr, samples.astype(np.float32, copy=False)


def _decode_with_ffmpeg(path: Path, sample_rate: int, max_seconds: float | None) -> tuple[int, np.ndarray]:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
        command = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(path),
        ]
        if max_seconds:
            command.extend(["-t", str(max_seconds)])
        command.extend([
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-f",
            "wav",
            tmp.name,
        ])
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or f"Could not decode {path.name}")
        return wavfile.read(tmp.name)


def _decode_with_afconvert(path: Path, sample_rate: int) -> tuple[int, np.ndarray]:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
        command = [
            "afconvert",
            str(path),
            tmp.name,
            "-f",
            "WAVE",
            "-d",
            "LEI16",
            "-c",
            "1",
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise RuntimeError(
                (completed.stderr.strip() or f"Could not decode {path.name}")
                + ". Install ffmpeg for robust MP3 decoding."
            )
        return wavfile.read(tmp.name)


def duration_seconds(path: Path) -> float | None:
    try:
        completed = subprocess.run(["afinfo", str(path)], capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            return None
        for line in completed.stdout.splitlines():
            if "estimated duration:" in line:
                value = line.split("estimated duration:", 1)[1].split("sec", 1)[0].strip()
                return float(value)
    except Exception:
        return None
    return None


def _to_mono_float(data: np.ndarray) -> np.ndarray:
    if data.ndim > 1:
        data = data.mean(axis=1)
    if np.issubdtype(data.dtype, np.integer):
        peak = float(np.iinfo(data.dtype).max)
        return data.astype(np.float32) / max(peak, 1.0)
    return data.astype(np.float32)


def _resample_linear(samples: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or len(samples) == 0:
        return samples
    target_len = int(math.ceil(len(samples) * target_rate / source_rate))
    source_x = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
    target_x = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
    return np.interp(target_x, source_x, samples).astype(np.float32)
