"""Integration tests for the JSON search API."""

from __future__ import annotations

from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from documents.services import upload_document

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def indexed_pdf(sample_pdf: Path) -> int:
    return upload_document(SimpleUploadedFile("mehnat.pdf", sample_pdf.read_bytes())).pk


def test_api_returns_ranked_results_with_page_and_percent(client: Client, indexed_pdf: int) -> None:
    body = client.get("/api/search/", {"q": "ish haqi qanday hisoblanadi"}).json()

    first = body["results"][0]
    assert body["count"] == len(body["results"]) > 0
    assert first["document"] == "mehnat.pdf"
    assert first["page"] == 2
    assert first["url"] == f"/documents/{indexed_pdf}/file/#page=2"
    assert first["percent"] == round(first["score"] * 100)
    assert first["evidence"] and first["evidence"] in first["text"]
    percents = [r["percent"] for r in body["results"]]
    assert percents == sorted(percents, reverse=True)


def test_api_respects_limit(client: Client, indexed_pdf: int) -> None:
    body = client.get("/api/search/", {"q": "mehnat", "limit": "1"}).json()

    assert body["count"] == 1


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"q": "  "},
        {"q": "ish", "limit": "0"},
        {"q": "ish", "limit": "abc"},
        {"q": "ish", "limit": "999"},
    ],
)
def test_api_rejects_bad_parameters_in_uzbek(client: Client, params: dict[str, str]) -> None:
    response = client.get("/api/search/", params)

    assert response.status_code == 400
    assert response.json()["error"]


def test_api_only_allows_get(client: Client) -> None:
    assert client.post("/api/search/", {"q": "ish"}).status_code == 405
