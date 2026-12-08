"""Download Hugging Face model snapshots into MODELS_DIR at image build time."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from huggingface_hub import list_repo_files, snapshot_download

CONFIG_PATTERNS = ["*.json", "*.txt", "*.model", "1_Pooling/*"]
IGNORE_PATTERNS = ["onnx/*", "imgs/*", "*.pt", "*.jpg", "*.webp"]


def local_dir_for(models_dir: Path, repo_id: str) -> Path:
    """Map a repo id to its folder, e.g. BAAI/bge-m3 -> MODELS_DIR/BAAI--bge-m3."""
    return models_dir / repo_id.replace("/", "--")


def weight_patterns(repo_id: str) -> list[str]:
    """Prefer safetensors weights; fall back to pytorch_model.bin when none exist."""
    files = list_repo_files(repo_id)
    if any(name.endswith(".safetensors") and "/" not in name for name in files):
        return ["*.safetensors"]
    return ["pytorch_model.bin"]


def download(repo_id: str, models_dir: Path) -> Path:
    """Download config, tokenizer and one weights format of a model."""
    target = local_dir_for(models_dir, repo_id)
    snapshot_download(
        repo_id,
        local_dir=target,
        allow_patterns=CONFIG_PATTERNS + weight_patterns(repo_id),
        ignore_patterns=IGNORE_PATTERNS,
    )
    return target


def main(repo_ids: list[str]) -> None:
    """Download every model into the staging dir, then copy it into MODELS_DIR."""
    models_dir = Path(os.environ.get("MODELS_DIR", "/models"))
    # The staging dir is a build cache mount, so an interrupted download resumes on rebuild.
    staging_dir = Path(os.environ.get("MODELS_STAGING_DIR", models_dir))
    for repo_id in repo_ids:
        staged = download(repo_id, staging_dir)
        target = local_dir_for(models_dir, repo_id)
        if staged != target:
            shutil.copytree(staged, target, ignore=shutil.ignore_patterns(".cache"))
        print(f"Model {repo_id} is in {target}")


if __name__ == "__main__":
    main(sys.argv[1:])
