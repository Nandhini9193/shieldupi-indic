"""Verify ADAPTION_API_KEY and inspect available datasets, runs, and base models.

Usage:
    python scripts/01_inspect_account.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def require_api_key() -> str:
    key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not key or key == "pt_live_your_key_here":
        print(
            "ERROR: ADAPTION_API_KEY is not set.\n"
            "1. Create a key at https://adaptionlabs.ai/app/settings?tab=api_keys\n"
            "2. Copy .env.example to .env and paste your key, OR run:\n"
            '   $env:ADAPTION_API_KEY="pt_live_..."\n',
            file=sys.stderr,
        )
        sys.exit(1)
    return key


def main() -> None:
    from adaption import Adaption

    client = Adaption(api_key=require_api_key())
    print("Connected to Adaption API successfully.\n")

    print("=== Available AutoScientist Training Models ===")
    try:
        models = client.autoscientist.list_models()
        print(models)
    except Exception as exc:
        print(f"Could not list AutoScientist models: {exc}")

    print("\n=== Available Training Models ===")
    try:
        tmodels = client.training_models.list()
        print(tmodels)
    except Exception as exc:
        print(f"Could not list training models: {exc}")

    print("\n=== Existing Datasets ===")
    try:
        ds_page = client.datasets.list(limit=10)
        items = list(ds_page)
        if not items:
            print("  (none yet)")
        for ds in items:
            print(f"  - {ds}")
    except Exception as exc:
        print(f"Could not list datasets: {exc}")

    print("\n=== Existing AutoScientist Runs ===")
    try:
        runs = list(client.autoscientist.list(limit=10))
        if not runs:
            print("  (none yet)")
        for r in runs:
            print(f"  - {r}")
    except Exception as exc:
        print(f"Could not list runs: {exc}")


if __name__ == "__main__":
    main()
