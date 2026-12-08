"""Gunicorn configuration: one process so heavy models are loaded exactly once."""

from __future__ import annotations

import os

bind = f"0.0.0.0:{os.environ.get('GUNICORN_PORT', '8000')}"
workers = 1
threads = 4
timeout = 120
accesslog = "-"
errorlog = "-"
