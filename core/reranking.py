"""Second-stage rerankers that turn first-stage candidate scores into final scores."""

from __future__ import annotations

from typing import Any, Protocol


class Reranker(Protocol):
    """Produces the final score of every candidate passage for a query."""

    def rerank(self, query: str, passages: list[str], scores: list[float]) -> list[float]:
        """Return final scores in [0, 1], one per passage, given first-stage scores."""
        ...

    def warm_up(self) -> None:
        """Load model weights ahead of the first request."""
        ...

    @property
    def is_enabled(self) -> bool:
        """Whether this reranker changes the first-stage scores."""
        ...


class NoopReranker:
    """Keeps first-stage (cosine) scores unchanged."""

    @property
    def is_enabled(self) -> bool:
        """Never changes scores."""
        return False

    def warm_up(self) -> None:
        """Nothing to load."""

    def rerank(self, query: str, passages: list[str], scores: list[float]) -> list[float]:
        """Return the first-stage scores as final scores."""
        return list(scores)


class CrossEncoderReranker:
    """Scores (query, passage) pairs jointly with a cross-encoder, loaded lazily."""

    def __init__(self, model_path: str, batch_size: int, num_threads: int | None = None) -> None:
        self.model_path = model_path
        self.batch_size = batch_size
        self.num_threads = num_threads
        self._model: Any = None

    @property
    def is_enabled(self) -> bool:
        """Always replaces first-stage scores."""
        return True

    def warm_up(self) -> None:
        """Load model weights ahead of the first request."""
        self._load()

    def rerank(self, query: str, passages: list[str], scores: list[float]) -> list[float]:
        """Return sigmoid(logit) relevance for each passage; first-stage scores are ignored."""
        if not passages:
            return []
        import torch

        relevance = self._load().predict(
            [(query, passage) for passage in passages],
            batch_size=self.batch_size,
            activation_fn=torch.nn.Sigmoid(),
            show_progress_bar=False,
        )
        return [float(value) for value in relevance]

    def _load(self) -> Any:
        """Import torch and sentence-transformers and load the model once."""
        if self._model is None:
            import torch
            from sentence_transformers import CrossEncoder

            if self.num_threads:
                torch.set_num_threads(self.num_threads)
            self._model = CrossEncoder(self.model_path, device="cpu")
        return self._model
