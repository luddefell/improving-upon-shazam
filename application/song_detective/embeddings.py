from __future__ import annotations

import numpy as np


EMBEDDING_MODEL_NAME = "spectral-stat-v1"


def extract_embedding(samples: np.ndarray, sample_rate: int) -> list[float]:
    """Return a small local audio embedding for orchestration and smoke ranking."""
    del sample_rate
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0:
        return [0.0] * 12

    frames = _frame(samples)
    if frames.size == 0:
        return [0.0] * 12

    window = np.hanning(frames.shape[1]).astype(np.float32)
    spectra = np.abs(np.fft.rfft(frames * window, axis=1)).astype(np.float32)
    spectrum_sum = np.maximum(spectra.sum(axis=1), 1e-8)
    freqs = np.linspace(0.0, 1.0, spectra.shape[1], dtype=np.float32)

    centroid = (spectra * freqs).sum(axis=1) / spectrum_sum
    bandwidth = np.sqrt(((freqs - centroid[:, None]) ** 2 * spectra).sum(axis=1) / spectrum_sum)
    cumulative = np.cumsum(spectra, axis=1)
    rolloff_index = (cumulative >= spectrum_sum[:, None] * 0.85).argmax(axis=1)
    rolloff = rolloff_index / max(spectra.shape[1] - 1, 1)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    zcr = np.mean(frames[:, 1:] * frames[:, :-1] < 0, axis=1)
    flatness = np.exp(np.mean(np.log(np.maximum(spectra, 1e-8)), axis=1)) / spectrum_sum

    raw = np.array(
        [
            centroid.mean(),
            centroid.std(),
            bandwidth.mean(),
            bandwidth.std(),
            rolloff.mean(),
            rolloff.std(),
            rms.mean(),
            rms.std(),
            zcr.mean(),
            zcr.std(),
            flatness.mean(),
            flatness.std(),
        ],
        dtype=np.float32,
    )
    norm = float(np.linalg.norm(raw))
    if norm <= 1e-8:
        return [0.0] * len(raw)
    return (raw / norm).round(6).tolist()


def embedding_similarity(query: list[float] | None, candidate: list[float] | None) -> float | None:
    if not query or not candidate or len(query) != len(candidate):
        return None
    query_array = np.asarray(query, dtype=np.float32)
    candidate_array = np.asarray(candidate, dtype=np.float32)
    denominator = float(np.linalg.norm(query_array) * np.linalg.norm(candidate_array))
    if denominator <= 1e-8:
        return None
    cosine = float(np.dot(query_array, candidate_array) / denominator)
    return round(float(np.clip((cosine + 1.0) / 2.0, 0.0, 1.0)), 4)


def _frame(samples: np.ndarray, frame_size: int = 1024, hop_size: int = 512) -> np.ndarray:
    if samples.size < frame_size:
        padded = np.zeros(frame_size, dtype=np.float32)
        padded[: samples.size] = samples
        return padded.reshape(1, frame_size)
    frame_count = 1 + (samples.size - frame_size) // hop_size
    indexes = np.arange(frame_size)[None, :] + hop_size * np.arange(frame_count)[:, None]
    return samples[indexes]
