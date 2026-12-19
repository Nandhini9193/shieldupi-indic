"""Upload, adapt, and optionally augment/expand the ShieldUPI-Indic dataset on Adaption.

Safe by default: previews estimated credits with `estimate=True` unless `--execute` is passed.

Usage:
    # 1. Upload seed dataset and preview credit estimate for adaptation
    python scripts/02_adapt_and_expand_data.py --mode upload

    # 2. Execute adaptation + optional synthetic augmentation
    python scripts/02_adapt_and_expand_data.py --mode upload --execute --domain-rows 150

    # 3. Alternative: invent dataset directly from a prompt (estimate first!)
    python scripts/02_adapt_and_expand_data.py --mode invent --rows 250
    python scripts/02_adapt_and_expand_data.py --mode invent --rows 250 --execute
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ARTIFACTS_DIR = ROOT / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT / ".env")

INVENT_PROMPT = (
    "Create a high-quality instruction-tuning dataset for Indian cyber-safety and "
    "UPI/banking fraud detection called ShieldUPI-Indic. Mix English (50%), Hinglish "
    "(35%), and South/regional Indic code-mixed SMS/WhatsApp messages (15% Tamil, "
    "Telugu, Kannada transliterated in Latin script). Include balanced examples of "
    "SCAM (UPI collect/QR-to-receive tricks, fake KYC/PAN block links, digital arrest "
    "CBI/TRAI/customs threats, Telegram YouTube/Maps review task scams, electricity "
    "bill threats, malicious wedding/challan APK files, AnyDesk screen-share scams, "
    "impersonation emergencies), SUSPICIOUS (ambiguous recruiter/delivery/new-number "
    "messages needing verification), and SAFE (legitimate masked bank OTP/debit/credit "
    "alerts, salary credits, IRCTC/BESCOM reminders, casual friend messages). "
    "Every completion MUST be valid JSON with exact keys: verdict (SCAM|SUSPICIOUS|SAFE), "
    "risk_score (0-100), category (snake_case), language (english|hinglish|indic_mix), "
    "red_flags (list of strings), explanation (1-2 clear sentences), safe_action "
    "(concrete steps; for SCAM always include 1930 and cybercrime.gov.in)."
)


def require_client():
    from adaption import Adaption

    key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not key or key == "pt_live_your_key_here":
        print("ERROR: Set ADAPTION_API_KEY in .env or environment first.", file=sys.stderr)
        sys.exit(1)
    return Adaption(api_key=key)


def save_state(dataset_id: str, extra: dict) -> None:
    state_path = ARTIFACTS_DIR / "dataset_state.json"
    payload = {"dataset_id": dataset_id, **extra}
    state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved dataset state to {state_path}")
    print(f"Dataset ID: {dataset_id}")


def download_dataset(client, dataset_id: str, out_path: Path) -> None:
    print(f"Downloading dataset {dataset_id} -> {out_path} ...")
    with client.datasets.with_streaming_response.download(
        dataset_id, file_format="jsonl"
    ) as resp:
        resp.stream_to_file(str(out_path))
    print(f"Saved adapted dataset to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["upload", "invent"], default="upload")
    parser.add_argument("--file", default=str(DATA_DIR / "seed_train.csv"))
    parser.add_argument("--name", default="shieldupi-indic-train")
    parser.add_argument("--rows", type=int, default=200, help="Row count for --mode invent")
    parser.add_argument("--domain-rows", type=int, default=0, help="Extra synthetic domain rows via augment")
    parser.add_argument("--general-rows", type=int, default=0, help="Extra general rows to reduce forgetting")
    parser.add_argument("--execute", action="store_true", help="Actually run and consume credits")
    parser.add_argument("--dataset-id", default=os.getenv("ADAPTION_DATASET_ID", "").strip())
    args = parser.parse_args()

    client = require_client()

    if args.mode == "invent":
        estimate = not args.execute
        print(f"Calling datasets.invent(rows={args.rows}, estimate={estimate}) ...")
        resp = client.datasets.invent(
            name=args.name,
            training_type="instruction_dataset",
            prompt=INVENT_PROMPT,
            rows=args.rows,
            estimate=estimate,
        )
        print("Response:", resp)
        if estimate:
            print("\nEstimate only — no credits spent. Re-run with --execute to create.")
            return

        ds_id = getattr(resp, "dataset_id", None) or getattr(resp, "id", None)
        if not ds_id:
            print("WARNING: Could not infer dataset_id automatically; inspect response above.")
            return
        save_state(ds_id, {"mode": "invent", "rows": args.rows, "name": args.name})
        print("Waiting for dataset completion ...")
        status = client.datasets.wait_for_completion(ds_id)
        print("Status:", status)
        download_dataset(client, ds_id, DATA_DIR / "adapted_train.jsonl")
        return

    # Mode: upload curated seed dataset
    dataset_id = args.dataset_id
    if not dataset_id:
        src_path = Path(args.file)
        if not src_path.exists():
            print(f"ERROR: Seed file not found: {src_path}. Run scripts/build_seed_data.py first.")
            sys.exit(1)
        print(f"Uploading seed dataset {src_path} ...")
        uploaded = client.datasets.upload_file(
            src_path,
            name=args.name,
            column_mapping={"prompt": "prompt", "completion": "completion"},
        )
        print("Upload response:", uploaded)
        dataset_id = getattr(uploaded, "dataset_id", None) or getattr(uploaded, "id", None)
        if not dataset_id:
            print("WARNING: Could not infer dataset_id automatically; inspect response above.")
            return
        save_state(dataset_id, {"mode": "upload", "source": str(src_path), "name": args.name})

    # Optional: estimate/run Adaptive Data optimization
    estimate = not args.execute
    print(f"\nCalling datasets.adapt(dataset_id={dataset_id}, estimate={estimate}) ...")
    adapt_resp = client.datasets.adapt(
        dataset_id,
        column_mapping={"prompt": "prompt", "completion": "completion"},
        training_type="instruction_dataset",
        estimate=estimate,
    )
    print("Adapt response:", adapt_resp)

    if args.domain_rows > 0 or args.general_rows > 0:
        print(
            f"\nCalling datasets.augment(dataset_id={dataset_id}, "
            f"domain_rows={args.domain_rows}, general_rows={args.general_rows}, "
            f"estimate={estimate}) ..."
        )
        aug_resp = client.datasets.augment(
            dataset_id,
            domain_rows=args.domain_rows,
            general_rows=args.general_rows,
            training_type="instruction_dataset",
            estimate=estimate,
        )
        print("Augment response:", aug_resp)

    if estimate:
        print("\nEstimate only — no credits spent. Re-run with --execute to process.")
        return

    print("\nWaiting for dataset completion ...")
    status = client.datasets.wait_for_completion(dataset_id)
    print("Final status:", status)

    try:
        eval_report = client.datasets.get_evaluation(dataset_id)
        (ARTIFACTS_DIR / "dataset_evaluation.json").write_text(
            str(eval_report), encoding="utf-8"
        )
        print("Saved dataset evaluation summary.")
    except Exception as exc:
        print(f"Note: get_evaluation skipped ({exc})")

    download_dataset(client, dataset_id, DATA_DIR / "adapted_train.jsonl")


if __name__ == "__main__":
    main()
