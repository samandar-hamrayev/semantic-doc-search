"""Text embedders: a sentence-transformers model and a deterministic fake for tests."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any, Protocol

_TOKEN = re.compile(r"\w+")


class Embedder(Protocol):
    """Turns texts into L2-normalized vectors of a fixed dimension."""

    model_id: str
    dimension: int

    def embed_query(self, text: str) -> list[float]:
        """Embed one search query."""
        ...

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of passages."""
        ...

    def warm_up(self) -> None:
        """Load model weights ahead of the first request."""
        ...

    @property
    def is_loaded(self) -> bool:
        """Whether model weights are in memory."""
        ...


def resolve_model_path(models_dir: str | Path, repo_id: str) -> str:
    """Return the baked local folder for a repo id, or the repo id itself when it is absent."""
    local = Path(models_dir) / repo_id.replace("/", "--")
    return str(local) if local.is_dir() else repo_id


class SentenceTransformerEmbedder:
    """Embedder backed by a sentence-transformers model, loaded lazily on first use."""

    def __init__(
        self,
        model_id: str,
        model_path: str,
        dimension: int,
        batch_size: int,
        num_threads: int | None = None,
        query_prefix: str = "",
        passage_prefix: str = "",
    ) -> None:
        self.model_id = model_id
        self.model_path = model_path
        self.dimension = dimension
        self.batch_size = batch_size
        self.num_threads = num_threads
        # Only for models whose config lacks query/document prompts (e.g. e5-instruct).
        self.query_prefix = query_prefix
        self.passage_prefix = passage_prefix
        self._model: Any = None

    @property
    def is_loaded(self) -> bool:
        """Whether model weights are in memory."""
        return self._model is not None

    def warm_up(self) -> None:
        """Load model weights ahead of the first request."""
        self._load()

    def embed_query(self, text: str) -> list[float]:
        """Embed one search query, applying the model's own query prompt if it has one."""
        return self._encode([self.query_prefix + text], is_query=True)[0]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of passages, applying the model's own document prompt if it has one."""
        return self._encode([self.passage_prefix + text for text in texts], is_query=False)

    def _encode(self, texts: list[str], is_query: bool) -> list[list[float]]:
        """Run the model and return unit-length vectors as plain lists."""
        model = self._load()
        encode = model.encode_query if is_query else model.encode_document
        vectors = encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.tolist()

    def _load(self) -> Any:
        """Import torch and sentence-transformers and load the model once."""
        if self._model is None:
            import torch
            from sentence_transformers import SentenceTransformer

            if self.num_threads:
                torch.set_num_threads(self.num_threads)
            self._model = SentenceTransformer(self.model_path, device="cpu")
        return self._model


class HashEmbedder:
    """Deterministic bag-of-words hashing embedder so tests run without model weights."""

    model_id = "hash"

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension

    @property
    def is_loaded(self) -> bool:
        """Always ready; there are no weights."""
        return True

    def warm_up(self) -> None:
        """Nothing to load."""

    def embed_query(self, text: str) -> list[float]:
        """Embed one search query."""
        return self._embed(text)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of passages."""
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        """Hash lower-cased tokens into buckets and L2-normalize the counts."""
        vector = [0.0] * self.dimension
        for token in _TOKEN.findall(text.lower()):
            digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
            vector[int.from_bytes(digest, "big") % self.dimension] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            # pgvector cannot compute cosine distance for a zero vector.
            vector[0] = 1.0
            return vector
        return [value / norm for value in vector]
