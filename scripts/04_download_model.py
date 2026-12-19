"""Download and extract the best trained checkpoint from an AutoScientist run.

Usage:
    python scripts/04_download_model.py
    python scripts/04_download_model.py --run-id autoscientist_run_...
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tarfile
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"
MODELS_DIR = ROOT / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT / ".env")


def load_run_id(cli_value: str) -> str:
    if cli_value:
        return cli_value.strip()
    env_val = os.getenv("ADAPTION_RUN_ID", "").strip()
    if env_val:
        return env_val
    state_path = ARTIFACTS_DIR / "autoscientist_run.json"
    if state_path.exists():
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if data.get("run_id"):
            return str(data["run_id"])
    print("ERROR: No run_id found. Pass --run-id or run 03_train_autoscientist.py first.", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    from adaption import Adaption

    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="")
    parser.add_argument("--out-dir", default=str(MODELS_DIR / "shieldupi-indic-adapter"))
    args = parser.parse_args()

    key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not key or key == "pt_live_your_key_here":
        print("ERROR: Set ADAPTION_API_KEY in .env or environment first.", file=sys.stderr)
        sys.exit(1)

    run_id = load_run_id(args.run_id)
    client = Adaption(api_key=key)

    run = client.autoscientist.get(run_id)
    status = getattr(run, "status", None)
    available = getattr(run, "download_available", None)
    print(f"Run {run_id} | status={status} | download_available={available}")

    if status != "succeeded":
        raise RuntimeError(f"Run is not finished successfully (status={status}).")
    if available is False:
        raise RuntimeError("Checkpoint download is not available for this run.")

    archive_path = MODELS_DIR / "best-checkpoint.tgz"
    print(f"Streaming checkpoint -> {archive_path} ...")
    with client.autoscientist.with_streaming_response.download(run_id) as resp:
        resp.stream_to_file(str(archive_path))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {archive_path} -> {out_dir} ...")
    with archive_path.open("rb") as f:
        magic = f.read(4)
    if magic == b"\x28\xb5\x2f\xfd":
        with tarfile.open(archive_path, "r:zst") as tar:
            tar.extractall(path=out_dir)
    else:
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(path=out_dir)

    print("\nExtracted files:")
    for p in sorted(out_dir.rglob("*")):
        if p.is_file():
            size_mb = p.stat().st_size / (1024 * 1024)
            print(f"  - {p.relative_to(out_dir)} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
