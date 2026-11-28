from __future__ import annotations

import importlib.util
import os
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

import numpy as np
from scipy.signal import resample_poly

from .embeddings import EMBEDDING_MODEL_NAME, extract_embedding


MERT_MODEL_ID = os.getenv("SONG_DETECTIVE_MERT_MODEL", "m-a-p/MERT-v1-95M")
MUQ_MODEL_ID = os.getenv("SONG_DETECTIVE_MUQ_MODEL", "OpenMuQ/MuQ-large-msd-iter")
CLAP_MODEL_ID = os.getenv("SONG_DETECTIVE_CLAP_MODEL", "laion/clap-htsat-unfused")
MODEL_STACK = {
    value.strip().lower()
    for value in os.getenv("SONG_DETECTIVE_MODEL_STACK", "mert,muq,clap").split(",")
    if value.strip()
}
MODEL_DIMENSIONS = {"mert": 768, "muq": 1024, "clap": 512}

PROFILE_PROMPTS = {
    "mood": {
        "euphoric": "euphoric, uplifting music",
        "melancholic": "melancholic, emotional music",
        "tense": "tense, suspenseful music",
        "calm": "calm, peaceful music",
        "aggressive": "aggressive, intense music",
        "romantic": "romantic, intimate music",
    },
    "instrumentation": {
        "piano": "music led by piano",
        "guitar": "music led by guitar",
        "synthesizer": "music led by synthesizers",
        "strings": "music led by orchestral strings",
        "drums": "music driven by drums and percussion",
        "vocals": "music with prominent singing vocals",
    },
    "genre": {
        "electronic": "electronic dance music",
        "hip-hop": "hip-hop and rap music",
        "rock": "rock music",
        "pop": "pop music",
        "jazz": "jazz music",
        "classical": "classical orchestral music",
        "acoustic": "acoustic folk music",
    },
    "production": {
        "bright": "bright polished production",
        "warm": "warm analog production",
        "dense": "dense layered production",
        "sparse": "sparse minimal production",
        "lo-fi": "lo-fi textured production",
        "cinematic": "wide cinematic production",
    },
}


@dataclass(frozen=True)
class RuntimeStatus:
    key: str
    name: str
    model_id: str
    provider: str
    state: str
    available: bool
    active: bool
    role: str
    dimensions: int
    sample_rate: int
    parameters: str
    capabilities: list[str]
    reason: str | None = None
    license: str | None = None
    paper: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}


class BaseRuntime:
    key = ""
    required_modules: tuple[str, ...] = ()

    def __init__(self) -> None:
        self.model = None
        self.processor = None
        self.torch = None
        self.device = "cpu"
        self.error: str | None = None

    @property
    def dependencies_available(self) -> bool:
        return all(importlib.util.find_spec(module) is not None for module in self.required_modules)

    @property
    def enabled(self) -> bool:
        return self.key in MODEL_STACK and self.dependencies_available and self.error is None

    def _configure_torch(self, torch: Any) -> None:
        requested = os.getenv("SONG_DETECTIVE_MODEL_DEVICE", "auto").lower()
        if requested in {"auto", "cuda"} and torch.cuda.is_available():
            self.device = "cuda"
        elif requested == "mps" and torch.backends.mps.is_available():
            self.device = "mps"
        else:
            self.device = "cpu"

    def _fail(self, exc: Exception) -> bool:
        self.error = f"{type(exc).__name__}: {exc}"
        self.model = None
        self.processor = None
        return False


class MertRuntime(BaseRuntime):
    key = "mert"
    required_modules = ("torch", "transformers")

    def load(self) -> bool:
        if self.model is not None:
            return True
        if not self.enabled:
            return False
        try:
            import torch
            from transformers import AutoModel, Wav2Vec2FeatureExtractor

            self.torch = torch
            self._configure_torch(torch)
            self.processor = Wav2Vec2FeatureExtractor.from_pretrained(MERT_MODEL_ID, trust_remote_code=True)
            self.model = AutoModel.from_pretrained(MERT_MODEL_ID, trust_remote_code=True).to(self.device).eval()
            return True
        except Exception as exc:  # pragma: no cover - optional heavyweight runtime
            return self._fail(exc)

    def embed_audio(self, samples: np.ndarray, sample_rate: int) -> list[float] | None:
        if not self.load():
            return None
        audio = _resample(samples, sample_rate, 24_000)
        inputs = self.processor(audio, sampling_rate=24_000, return_tensors="pt")
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with self.torch.inference_mode():
            output = self.model(**inputs, output_hidden_states=True)
            layer_vectors = self.torch.stack([layer.mean(dim=1) for layer in output.hidden_states[-4:]])
            embedding = layer_vectors.mean(dim=0)[0]
        return _normalise(embedding.detach().float().cpu().numpy())


class MuQRuntime(BaseRuntime):
    key = "muq"
    required_modules = ("torch", "muq")

    def load(self) -> bool:
        if self.model is not None:
            return True
        if not self.enabled:
            return False
        try:
            import torch
            from muq import MuQ

            self.torch = torch
            self._configure_torch(torch)
            self.model = MuQ.from_pretrained(MUQ_MODEL_ID).to(self.device).eval()
            return True
        except Exception as exc:  # pragma: no cover - optional heavyweight runtime
            return self._fail(exc)

    def embed_audio(self, samples: np.ndarray, sample_rate: int) -> list[float] | None:
        if not self.load():
            return None
        audio = _resample(samples, sample_rate, 24_000)
        waveform = self.torch.tensor(audio, dtype=self.torch.float32, device=self.device).unsqueeze(0)
        with self.torch.inference_mode():
            output = self.model(waveform, output_hidden_states=True)
            embedding = output.last_hidden_state.mean(dim=1)[0]
        return _normalise(embedding.detach().float().cpu().numpy())


class ClapRuntime(BaseRuntime):
    key = "clap"
    required_modules = ("torch", "transformers")

    def load(self) -> bool:
        if self.model is not None:
            return True
        if not self.enabled:
            return False
        try:
            import torch
            from transformers import ClapModel, ClapProcessor

            self.torch = torch
            self._configure_torch(torch)
            self.processor = ClapProcessor.from_pretrained(CLAP_MODEL_ID)
            self.model = ClapModel.from_pretrained(CLAP_MODEL_ID).to(self.device).eval()
            return True
        except Exception as exc:  # pragma: no cover - optional heavyweight runtime
            return self._fail(exc)

    def embed_audio(self, samples: np.ndarray, sample_rate: int) -> list[float] | None:
        if not self.load():
            return None
        audio = _resample(samples, sample_rate, 48_000)
        inputs = self.processor(audios=audio, sampling_rate=48_000, return_tensors="pt")
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with self.torch.inference_mode():
            embedding = self.model.get_audio_features(**inputs)[0]
        return _normalise(embedding.detach().float().cpu().numpy())

    @lru_cache(maxsize=128)
    def embed_text(self, text: str) -> tuple[float, ...] | None:
        if not self.load():
            return None
        inputs = self.processor(text=[text], return_tensors="pt", padding=True)
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with self.torch.inference_mode():
            embedding = self.model.get_text_features(**inputs)[0]
        return tuple(_normalise(embedding.detach().float().cpu().numpy()))


_runtimes: dict[str, BaseRuntime] = {
    "mert": MertRuntime(),
    "muq": MuQRuntime(),
    "clap": ClapRuntime(),
}


def active_model_embeddings(samples: np.ndarray, sample_rate: int) -> dict[str, list[float]]:
    embeddings: dict[str, list[float]] = {}
    for key, runtime in _runtimes.items():
        vector = runtime.embed_audio(samples, sample_rate)
        if vector:
            embeddings[key] = vector
    if not embeddings:
        embeddings["baseline"] = extract_embedding(samples, sample_rate)
    return embeddings


def fused_embedding(embeddings: dict[str, list[float]]) -> list[float]:
    ordered = [embeddings[key] for key in ("mert", "muq", "clap") if embeddings.get(key)]
    if not ordered:
        return embeddings.get("baseline", [])
    scale = float(np.sqrt(len(ordered)))
    return [round(value / scale, 7) for vector in ordered for value in vector]


def active_audio_embedding(samples: np.ndarray, sample_rate: int) -> list[float]:
    return fused_embedding(active_model_embeddings(samples, sample_rate))


def active_text_embedding(text: str) -> list[float] | None:
    runtime = _runtimes["clap"]
    if not isinstance(runtime, ClapRuntime) or not text.strip():
        return None
    embedding = runtime.embed_text(text.strip())
    return list(embedding) if embedding is not None else None


def profile_from_model_embeddings(embeddings: dict[str, list[float]] | None, top_k: int = 3) -> dict[str, Any] | None:
    if not embeddings or not embeddings.get("clap"):
        return None
    runtime = _runtimes["clap"]
    if not isinstance(runtime, ClapRuntime):
        return None
    query = np.asarray(embeddings["clap"], dtype=np.float32)
    groups: dict[str, list[dict[str, Any]]] = {}
    for group, prompts in PROFILE_PROMPTS.items():
        labels = list(prompts)
        text_embeddings = [runtime.embed_text(prompts[label]) for label in labels]
        if any(vector is None for vector in text_embeddings):
            return None
        logits = np.array([float(np.dot(query, vector)) for vector in text_embeddings], dtype=np.float32)
        probabilities = _softmax(logits / 0.07)
        ranked = sorted(zip(labels, probabilities.tolist()), key=lambda item: item[1], reverse=True)[:top_k]
        groups[group] = [{"label": label, "score": round(score, 4)} for label, score in ranked]
    return {
        "model": CLAP_MODEL_ID,
        "method": "zero-shot audio-text similarity",
        "groups": groups,
        "disclaimer": "Scores are relative to the prompt set, not calibrated genre or mood probabilities.",
    }


def model_registry() -> dict[str, Any]:
    statuses = [_status(key, runtime).to_dict() for key, runtime in _runtimes.items()]
    active = [status for status in statuses if status["active"]]
    return {
        "focus": "machine learning for music understanding",
        "active_model": " + ".join(status["name"] for status in active) or EMBEDDING_MODEL_NAME,
        "ensemble": {
            "name": active_model_name(),
            "dimensions": active_model_dimensions(),
            "strategy": "late-fusion cosine ensemble",
            "active_models": [status["key"] for status in active],
        },
        "runtime": statuses[0] if statuses else {},
        "models": statuses,
        "taxonomy": PROFILE_PROMPTS,
        "hardware_profile": {
            "recommended": "NVIDIA GPU with 24 GB VRAM, 32 GB system RAM, and 20 GB model/cache storage",
            "precision": "MuQ fp32; MERT and CLAP fp32 by default",
        },
    }


def active_model_name() -> str:
    active = [key for key, runtime in _runtimes.items() if runtime.enabled]
    return f"music-foundation-ensemble-v1:{'+'.join(active)}" if active else EMBEDDING_MODEL_NAME


def active_model_dimensions() -> int:
    dimensions = sum(MODEL_DIMENSIONS[key] for key, runtime in _runtimes.items() if runtime.enabled)
    return dimensions or 12


def using_clap() -> bool:
    return _runtimes["clap"].enabled


def _status(key: str, runtime: BaseRuntime) -> RuntimeStatus:
    metadata = {
        "mert": {
            "name": "MERT-v1-95M",
            "model_id": MERT_MODEL_ID,
            "provider": "Hugging Face Transformers",
            "role": "music-specific acoustic representation learning",
            "sample_rate": 24_000,
            "parameters": "95M",
            "capabilities": ["music similarity", "timbre", "rhythm", "pitch-aware features"],
            "license": "CC-BY-NC-4.0",
            "paper": "https://arxiv.org/abs/2306.00107",
        },
        "muq": {
            "name": "MuQ large",
            "model_id": MUQ_MODEL_ID,
            "provider": "OpenMuQ",
            "role": "self-supervised music representation with Mel-RVQ targets",
            "sample_rate": 24_000,
            "parameters": "~300M",
            "capabilities": ["music similarity", "MIR features", "transformation robustness", "structure"],
            "license": "CC-BY-NC-4.0",
            "paper": "https://arxiv.org/abs/2501.01108",
        },
        "clap": {
            "name": "CLAP HTSAT",
            "model_id": CLAP_MODEL_ID,
            "provider": "Hugging Face Transformers",
            "role": "joint audio-language representation learning",
            "sample_rate": 48_000,
            "parameters": "~153M",
            "capabilities": ["audio-text retrieval", "zero-shot mood", "instrumentation", "genre and production tags"],
            "license": "Apache-2.0",
            "paper": "https://arxiv.org/abs/2211.06687",
        },
    }[key]
    selected = key in MODEL_STACK
    available = runtime.dependencies_available
    active = selected and available and runtime.error is None
    if runtime.error:
        state, reason = "error", runtime.error
    elif not selected:
        state, reason = "disabled", f"Add {key} to SONG_DETECTIVE_MODEL_STACK to enable it."
    elif not available:
        state, reason = "runtime-missing", "Install requirements-ml.txt or use the GPU container profile."
    elif runtime.model is None:
        state, reason = "ready-to-load", "Adapter implemented; checkpoint loads lazily on first inference."
    else:
        state, reason = "active", None
    return RuntimeStatus(
        key=key,
        dimensions=MODEL_DIMENSIONS[key],
        state=state,
        available=available,
        active=active,
        reason=reason,
        **metadata,
    )


def _resample(samples: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    samples = np.asarray(samples, dtype=np.float32)
    if source_rate == target_rate:
        return samples
    divisor = int(np.gcd(source_rate, target_rate))
    return resample_poly(samples, target_rate // divisor, source_rate // divisor).astype(np.float32)


def _normalise(vector: np.ndarray) -> list[float]:
    vector = np.asarray(vector, dtype=np.float32)
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-8:
        return [0.0] * int(vector.size)
    return (vector / norm).round(7).tolist()


def _softmax(values: np.ndarray) -> np.ndarray:
    shifted = values - np.max(values)
    exponential = np.exp(shifted)
    return exponential / np.maximum(exponential.sum(), 1e-8)
