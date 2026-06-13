from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from scipy import signal


@dataclass(frozen=True)
class Fingerprint:
    hash: str
    time_bin: int


def extract_fingerprints(
    samples: np.ndarray,
    sample_rate: int,
    fan_value: int = 3,
    min_time_delta: int = 1,
    max_time_delta: int = 10,
) -> list[Fingerprint]:
    if len(samples) < sample_rate:
        return []

    frequencies, times, spectrogram = signal.spectrogram(
        samples,
        fs=sample_rate,
        window="hann",
        nperseg=1024,
        noverlap=768,
        mode="magnitude",
    )
    del frequencies, times
    log_spec = np.log1p(spectrogram)
    peaks = _find_constellation_peaks(log_spec)
    by_time: dict[int, list[int]] = defaultdict(list)
    for freq_bin, time_bin in peaks:
        by_time[int(time_bin)].append(int(freq_bin))

    fingerprints: list[Fingerprint] = []
    sorted_times = sorted(by_time)
    for time_bin in sorted_times:
        anchor_freqs = by_time[time_bin][:fan_value]
        for delta in range(min_time_delta, max_time_delta + 1):
            target_time = time_bin + delta
            if target_time not in by_time:
                continue
            for anchor_freq in anchor_freqs:
                for target_freq in by_time[target_time][:fan_value]:
                    fingerprints.append(
                        Fingerprint(
                            hash=_hash_pair(anchor_freq, target_freq, delta),
                            time_bin=time_bin,
                        )
                    )
    return fingerprints


def match_fingerprints(
    clip_fingerprints: list[Fingerprint],
    index: dict[str, list[tuple[str, int]]],
) -> list[dict]:
    votes: Counter[tuple[str, int]] = Counter()
    raw_hits: Counter[str] = Counter()
    for fp in clip_fingerprints:
        for track_id, track_time in index.get(fp.hash, []):
            offset = track_time - fp.time_bin
            votes[(track_id, offset)] += 1
            raw_hits[track_id] += 1

    grouped: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for (track_id, offset), count in votes.items():
        grouped[track_id].append((offset, count))

    results = []
    clip_count = max(len(clip_fingerprints), 1)
    for track_id, offset_counts in grouped.items():
        best_offset, aligned = max(offset_counts, key=lambda item: item[1])
        offset_agreement = aligned / max(raw_hits[track_id], 1)
        confidence = min(0.99, (aligned / clip_count) * 9.5 + offset_agreement * 0.18)
        results.append(
            {
                "track_id": track_id,
                "confidence": round(float(confidence), 4),
                "aligned_hashes": int(aligned),
                "raw_hash_hits": int(raw_hits[track_id]),
                "best_offset_bins": int(best_offset),
                "offset_agreement": round(float(offset_agreement), 4),
            }
        )
    return sorted(results, key=lambda item: item["confidence"], reverse=True)


def _find_constellation_peaks(log_spec: np.ndarray) -> list[tuple[int, int]]:
    peaks: list[tuple[int, int]] = []
    threshold = float(np.percentile(log_spec, 90))
    for time_bin in range(log_spec.shape[1]):
        column = log_spec[:, time_bin]
        candidate_bins = np.argpartition(column, -4)[-4:]
        candidate_bins = candidate_bins[np.argsort(column[candidate_bins])[::-1]]
        for freq_bin in candidate_bins:
            if column[freq_bin] >= threshold:
                peaks.append((int(freq_bin), time_bin))
    return peaks


def _hash_pair(anchor_freq: int, target_freq: int, delta: int) -> str:
    payload = f"{anchor_freq}|{target_freq}|{delta}".encode("utf-8")
    return hashlib.sha1(payload).hexdigest()[:20]
