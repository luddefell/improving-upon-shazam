import numpy as np

from song_detective import music_models
from song_detective.model_adapters import model_similarity_scores


def test_fused_embedding_keeps_model_blocks_and_normalizes_ensemble_weight():
    bundle = {
        "mert": [1.0, 0.0],
        "muq": [0.0, 1.0],
        "clap": [0.5, 0.5],
    }

    fused = music_models.fused_embedding(bundle)

    assert len(fused) == 6
    assert fused[:2] == [round(1 / np.sqrt(3), 7), 0.0]
    assert fused[-2:] == [round(0.5 / np.sqrt(3), 7)] * 2


def test_model_registry_exposes_original_three_model_stack():
    registry = music_models.model_registry()

    assert [model["key"] for model in registry["models"]] == ["mert", "muq", "clap"]
    assert registry["models"][0]["model_id"] == "m-a-p/MERT-v1-95M"
    assert registry["models"][1]["model_id"] == "OpenMuQ/MuQ-large-msd-iter"
    assert registry["models"][2]["model_id"] == "laion/clap-htsat-unfused"
    assert registry["hardware_profile"]["recommended"].startswith("NVIDIA GPU")


def test_model_similarity_scores_remain_attributable():
    query = {"mert": [1.0, 0.0], "muq": [0.0, 1.0], "clap": [1.0, 1.0]}
    candidate = {"mert": [1.0, 0.0], "muq": [1.0, 0.0], "clap": [1.0, 1.0]}

    scores = model_similarity_scores(query, candidate)

    assert scores["mert"] == 1.0
    assert scores["muq"] == 0.5
    assert scores["clap"] == 1.0
