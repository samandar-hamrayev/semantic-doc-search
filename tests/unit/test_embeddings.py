"""Tests for embedder helpers and the fake embedder."""

from __future__ import annotations

import math
from pathlib import Path

from core.embeddings import HashEmbedder, SentenceTransformerEmbedder, resolve_model_path


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_hash_embedder_returns_unit_vectors_of_configured_size() -> None:
    vector = HashEmbedder(64).embed_query("ish haqi hisoblanadi")

    assert len(vector) == 64
    assert math.isclose(_dot(vector, vector), 1.0)


def test_hash_embedder_is_deterministic_and_rewards_overlap() -> None:
    embedder = HashEmbedder(256)
    query = embedder.embed_query("ish haqi")
    related, unrelated = embedder.embed_passages(["ish haqi to'lanadi", "yillik ta'til"])

    assert query == embedder.embed_query("ish haqi")
    assert _dot(query, related) > _dot(query, unrelated)


def test_hash_embedder_never_returns_zero_vector() -> None:
    assert any(HashEmbedder(8).embed_query("   "))


def test_resolves_baked_model_folder(tmp_path: Path) -> None:
    (tmp_path / "BAAI--bge-m3").mkdir()

    assert resolve_model_path(tmp_path, "BAAI/bge-m3") == str(tmp_path / "BAAI--bge-m3")
    assert resolve_model_path(tmp_path, "intfloat/e5-base") == "intfloat/e5-base"


def test_only_e5_models_get_prefixes_and_loading_is_lazy() -> None:
    e5 = SentenceTransformerEmbedder("intfloat/multilingual-e5-base", "x", 768, 16)
    bge = SentenceTransformerEmbedder("BAAI/bge-m3", "x", 1024, 16)

    assert e5.uses_e5_prefixes and not bge.uses_e5_prefixes
    assert not bge.is_loaded
