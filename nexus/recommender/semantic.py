"""Optional semantic similarity backends.

The default backend is deterministic token overlap. A Sentence Transformers
model is used only when explicitly selected in Settings, and only if it is
already installed; inference stays local and lazy.
"""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

MODEL_NAME = "all-MiniLM-L6-v2"


class SemanticModel:
    """Lazy wrapper with a guaranteed token-overlap fallback."""

    def __init__(self, requested: str = "auto") -> None:
        self.requested = requested
        self.backend = "token"
        self._model = None
        self._attempted = False
        self._embeddings: dict[str, list[float]] = {}
        self.note = "Token-overlap similarity (deterministic)."
        if requested == "sentence-transformers":
            self._attempted = True
            self._try_load()

    def _try_load(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            self._model = SentenceTransformer(MODEL_NAME)
            self.backend = "sentence-transformers"
            self.note = f"Sentence Transformers {MODEL_NAME} (local)."
        except Exception as exc:  # ImportError or model load failure
            log.info("sentence-transformers unavailable, using token similarity: %s", exc)
            self._model = None
            self.backend = "token"
            self.note = "Token-overlap similarity (sentence-transformers not available)."

    @property
    def active(self) -> bool:
        return self._model is not None

    def similarity(self, text_a: str, text_b: str, cache_key: str) -> float | None:
        """Return an embedding cosine, or None when the fallback is active."""
        if self._model is None or not text_a.strip() or not text_b.strip():
            return None
        try:
            import numpy as np

            vectors = self._model.encode([text_a, text_b], normalize_embeddings=True)
            a, b = np.asarray(vectors[0]), np.asarray(vectors[1])
            value = float(np.dot(a, b))
            self._embeddings[cache_key] = vectors[1].tolist()
            return max(0.0, min(1.0, value))
        except Exception as exc:
            log.warning("semantic inference failed: %s", exc)
            return None
