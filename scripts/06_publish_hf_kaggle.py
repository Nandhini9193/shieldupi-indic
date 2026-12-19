"""Publish ShieldUPI-Indic dataset and model artifacts to Hugging Face Hub and Kaggle.

Safe by default: runs in dry-run preview mode unless `--execute` is passed.

Usage:
    # Preview what will be published
    python scripts/06_publish_hf_kaggle.py --target hf

    # Publish dataset + model card to Hugging Face
    python scripts/06_publish_hf_kaggle.py --target hf --execute

    # Publish dataset via Adaption's native publisher
    python scripts/06_publish_hf_kaggle.py --target adaption-hf --dataset-id <DS_ID> --execute
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODELS_DIR = ROOT / "models"
DOCS_DIR = ROOT / "docs"
load_dotenv(ROOT / ".env")


def publish_huggingface(execute: bool) -> None:
    token = os.getenv("HF_TOKEN", "").strip()
    user = os.getenv("HF_USERNAME", "").strip()
    model_repo_name = os.getenv("HF_MODEL_REPO", "shieldupi-indic").strip()
    dataset_repo_name = os.getenv("HF_DATASET_REPO", "shieldupi-indic-dataset").strip()

    dataset_repo = f"{user}/{dataset_repo_name}" if user else f"<HF_USERNAME>/{dataset_repo_name}"
    model_repo = f"{user}/{model_repo_name}" if user else f"<HF_USERNAME>/{model_repo_name}"
    adapter_dir = MODELS_DIR / "shieldupi-indic-adapter"

    print(f"[Hugging Face Dataset] Repo: {dataset_repo}")
    print(f"  Files: seed_train.jsonl, seed_train.csv, eval_benchmark.jsonl, eval_benchmark.csv, DATASET_CARD.md")
    if (DATA_DIR / "adapted_train.jsonl").exists():
        print("  + adapted_train.jsonl (from Adaption)")

    print(f"[Hugging Face Model]   Repo: {model_repo}")
    print(f"  Adapter dir: {adapter_dir} (exists={adapter_dir.exists()})")
    print(f"  Model card:  {DOCS_DIR / 'MODEL_CARD.md'}")

    if not execute:
        print("\nDry run only. Set HF_TOKEN & HF_USERNAME in .env and re-run with --execute.")
        return

    if not token or not user:
        print("ERROR: HF_TOKEN and HF_USERNAME must be set in .env.", file=sys.stderr)
        sys.exit(1)

    from huggingface_hub import HfApi

    api = HfApi(token=token)
    api.create_repo(dataset_repo, repo_type="dataset", exist_ok=True)
    for fname in ["seed_train.jsonl", "seed_train.csv", "eval_benchmark.jsonl", "eval_benchmark.csv", "adapted_train.jsonl"]:
        p = DATA_DIR / fname
        if p.exists():
            api.upload_file(path_or_fileobj=str(p), path_in_repo=fname, repo_id=dataset_repo, repo_type="dataset")
    api.upload_file(
        path_or_fileobj=str(DOCS_DIR / "DATASET_CARD.md"),
        path_in_repo="README.md",
        repo_id=dataset_repo,
        repo_type="dataset",
    )
    print(f"Uploaded dataset -> https://huggingface.co/datasets/{dataset_repo}")

    if adapter_dir.exists() and any(adapter_dir.iterdir()):
        api.create_repo(model_repo, repo_type="model", exist_ok=True)
        api.upload_folder(folder_path=str(adapter_dir), repo_id=model_repo, repo_type="model")
        api.upload_file(
            path_or_fileobj=str(DOCS_DIR / "MODEL_CARD.md"),
            path_in_repo="README.md",
            repo_id=model_repo,
            repo_type="model",
        )
        print(f"Uploaded model -> https://huggingface.co/{model_repo}")
    else:
        print("NOTE: No downloaded adapter found yet in models/shieldupi-indic-adapter — run 04_download_model.py first.")


def publish_adaption_native(target: str, dataset_id: str, execute: bool) -> None:
    platform = "huggingface" if target == "adaption-hf" else "kaggle"
    print(f"[Adaption Native Publish] dataset_id={dataset_id} -> target={platform}")
    if not execute:
        print("Dry run only. Re-run with --execute after setting ADAPTION_API_KEY and --dataset-id.")
        return

    from adaption import Adaption

    key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not key or not dataset_id:
        print("ERROR: ADAPTION_API_KEY and --dataset-id are required.", file=sys.stderr)
        sys.exit(1)

    client = Adaption(api_key=key)
    resp = client.datasets.publish(dataset_id, target=platform)
    print("Publish response:", resp)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["hf", "adaption-hf", "adaption-kaggle"], default="hf")
    parser.add_argument("--dataset-id", default=os.getenv("ADAPTION_DATASET_ID", "").strip())
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()

    if args.target == "hf":
        publish_huggingface(args.execute)
    else:
        publish_adaption_native(args.target, args.dataset_id, args.execute)


if __name__ == "__main__":
    main()
