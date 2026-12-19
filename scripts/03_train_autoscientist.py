"""Launch and monitor an AutoScientist fine-tuning run for ShieldUPI-Indic.

Usage:
    # Recommend hyperparams first (no training launched)
    python scripts/03_train_autoscientist.py --dataset-id <DS_ID> --recommend-only

    # Launch AutoScientist run
    python scripts/03_train_autoscientist.py --dataset-id <DS_ID> --target-win-rate 0.80 --max-iterations 3
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = ROOT / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT / ".env")


def load_dataset_id(cli_value: str) -> str:
    if cli_value:
        return cli_value.strip()
    env_val = os.getenv("ADAPTION_DATASET_ID", "").strip()
    if env_val:
        return env_val
    state_path = ARTIFACTS_DIR / "dataset_state.json"
    if state_path.exists():
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if data.get("dataset_id"):
            return str(data["dataset_id"])
    print(
        "ERROR: No dataset_id provided. Pass --dataset-id or run 02_adapt_and_expand_data.py first.",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    from adaption import Adaption

    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-id", default="")
    parser.add_argument("--model", default="", help="Optional base model ID from list_models()")
    parser.add_argument("--training-method", choices=["instruction", "alignment"], default="instruction")
    parser.add_argument("--target-win-rate", type=float, default=0.80)
    parser.add_argument("--max-iterations", type=int, default=3)
    parser.add_argument("--domain-rows", type=int, default=50)
    parser.add_argument("--general-rows", type=int, default=20)
    parser.add_argument("--recommend-only", action="store_true")
    parser.add_argument("--no-wait", action="store_true")
    args = parser.parse_args()

    key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not key or key == "pt_live_your_key_here":
        print("ERROR: Set ADAPTION_API_KEY in .env or environment first.", file=sys.stderr)
        sys.exit(1)

    dataset_id = load_dataset_id(args.dataset_id)
    client = Adaption(api_key=key)

    print("=== Checking recommended hyperparameters ===")
    rec_kwargs = {"dataset_id": dataset_id}
    if args.model:
        rec_kwargs["model"] = args.model
    if args.domain_rows > 0:
        rec_kwargs["augmentation_domain_rows"] = args.domain_rows
    if args.general_rows > 0:
        rec_kwargs["augmentation_general_rows"] = args.general_rows

    try:
        rec = client.autoscientist.recommend_hyperparams(**rec_kwargs)
        print("Recommended config:", rec)
    except Exception as exc:
        print(f"Note: recommend_hyperparams returned error ({exc})")

    if args.recommend_only:
        print("\n--recommend-only set; exiting without launching training.")
        return

    create_kwargs = {
        "dataset_id": dataset_id,
        "training_method": args.training_method,
        "data_format": "instruction",
        "column_mapping": {"prompt": "prompt", "completion": "completion"},
        "target_win_rate": args.target_win_rate,
        "max_iterations": args.max_iterations,
    }
    if args.model:
        create_kwargs["model"] = args.model
    if args.domain_rows > 0:
        create_kwargs["augmentation_domain_rows"] = args.domain_rows
    if args.general_rows > 0:
        create_kwargs["augmentation_general_rows"] = args.general_rows

    print(f"\nLaunching AutoScientist run with params: {create_kwargs}")
    run = client.autoscientist.create(**create_kwargs)
    run_id = getattr(run, "id", None)
    print(f"Run started! ID: {run_id}")
    print("Run object:", run)

    state_path = ARTIFACTS_DIR / "autoscientist_run.json"
    state_path.write_text(
        json.dumps({"run_id": run_id, "dataset_id": dataset_id, "params": create_kwargs}, indent=2),
        encoding="utf-8",
    )
    print(f"Saved run state to {state_path}")

    if args.no_wait or not run_id:
        print("Re-run 04_download_model.py once status becomes 'succeeded'.")
        return

    print("\nWaiting for AutoScientist completion (this can take several minutes) ...")
    final_run = client.autoscientist.wait_for_completion(run_id)
    print("Final run status:", getattr(final_run, "status", "unknown"))
    print("Final run details:", final_run)
    state_path.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "dataset_id": dataset_id,
                "status": getattr(final_run, "status", "unknown"),
                "download_available": getattr(final_run, "download_available", None),
                "raw": str(final_run),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
