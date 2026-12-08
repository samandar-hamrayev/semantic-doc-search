"""Errors raised by document use-cases."""

from __future__ import annotations


class UploadError(Exception):
    """An upload was rejected; the message is shown to the user in Uzbek."""


class DocumentGone(Exception):
    """The document row was deleted while it was being indexed."""
