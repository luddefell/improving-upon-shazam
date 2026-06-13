import numpy as np

from song_detective.fingerprint import extract_fingerprints, match_fingerprints


def test_known_signal_matches_itself():
    sample_rate = 16_000
    t = np.linspace(0, 4, sample_rate * 4, endpoint=False)
    samples = (
        0.7 * np.sin(2 * np.pi * 440 * t)
        + 0.4 * np.sin(2 * np.pi * 880 * t)
        + 0.25 * np.sin(2 * np.pi * 1320 * t)
    ).astype(np.float32)

    full = extract_fingerprints(samples, sample_rate)
    clip = extract_fingerprints(samples[sample_rate : sample_rate * 3], sample_rate)
    index = {}
    for fp in full:
        index.setdefault(fp.hash, []).append(("synthetic-track", fp.time_bin))

    matches = match_fingerprints(clip, index)

    assert matches
    assert matches[0]["track_id"] == "synthetic-track"
    assert matches[0]["aligned_hashes"] > 0
