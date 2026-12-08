"""Tests for the health check and home page."""

from __future__ import annotations

import pytest
from django.test import Client


@pytest.mark.django_db
def test_health_reports_database_ok(client: Client) -> None:
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"db": "ok", "model_loaded": True, "reranker": "disabled"}


def test_home_page_renders(client: Client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Semantik qidiruv" in response.content.decode()
