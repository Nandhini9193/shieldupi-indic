"""Evaluate ShieldUPI-Indic models on the held-out 20-item eval benchmark.

Supports:
  --mode heuristic   Transparent keyword baseline (real runnable baseline, no GPU needed)
  --mode hosted      Adaption hosted chat model via ADAPTION_API_KEY
  --mode hf          Local Hugging Face base model + optional LoRA adapter
  --mode compare     Render comparison chart from saved result JSON files

Examples:
  python scripts/05_evaluate_benchmark.py --mode heuristic --tag keyword_baseline
  python scripts/05_evaluate_benchmark.py --mode hosted --model <hosted-model-id> --tag base_llm
  python scripts/05_evaluate_benchmark.py --mode hf --base-model <hf-id> --adapter-dir models/shieldupi-indic-adapter --tag shieldupi_ft
  python scripts/05_evaluate_benchmark.py --mode compare --inputs artifacts/eval_keyword_baseline.json artifacts/eval_base_llm.json artifacts/eval_shieldupi_ft.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ARTIFACTS_DIR = ROOT / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT / ".env")

VALID_VERDICTS = ("SCAM", "SUSPICIOUS", "SAFE")


def load_benchmark(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def extract_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            obj = json.loads(match.group(0))
            return obj if isinstance(obj, dict) else None
        except json.JSONDecodeError:
            return None


def heuristic_predict(message: str) -> str:
    """Simple transparent English-only keyword baseline (intentionally shows why
    generic rules miss Hinglish/indic_mix nuance and flag legit OTP/bank alerts)."""
    m = message.lower()
    scam_kw = ["otp", "kyc", "blocked", "suspend", "arrest", "apk", "anydesk", "qr", "pin", "lottery", "reward points", "expire", "urgent", "urgent:", "police"]
    susp_kw = ["whatsapp", "telegram", "link", "offer", "sale", "delivery"]
    hits = [k for k in scam_kw if k in m]
    if len(hits) >= 2 or any(k in m for k in [".xyz", ".click", ".apk", "anydesk", "rustdesk"]):
        verdict = "SCAM"
        score = min(95, 65 + 10 * len(hits))
        action = "Be cautious and verify directly with your bank or official app. Report fraud to 1930."
    elif hits or any(k in m for k in susp_kw):
        verdict = "SUSPICIOUS"
        score = 55
        action = "Verify independently before clicking links or sharing information."
    else:
        verdict = "SAFE"
        score = 15
        action = "No obvious keyword flags detected."
    return json.dumps({
        "verdict": verdict,
        "risk_score": score,
        "category": "keyword_rule",
        "language": "unknown",
        "red_flags": hits,
        "explanation": "Matched basic English keyword heuristic.",
        "safe_action": action,
    })


def score_predictions(rows: list[dict], raw_outputs: list[str], tag: str) -> dict:
    total = len(rows)
    valid_json = 0
    correct = 0
    scam_total = 0
    scam_recalled = 0
    safe_total = 0
    safe_false_pos = 0
    helpline_ok = 0
    score_errors = []
    confusion: dict[str, dict[str, int]] = {g: {p: 0 for p in VALID_VERDICTS} for g in VALID_VERDICTS}
    details = []

    for row, raw in zip(rows, raw_outputs):
        gold = row["verdict"]
        gold_score = int(row["risk_score"])
        parsed = extract_json(raw)

        pred = None
        pred_score = None
        action_text = ""
        if parsed:
            valid_json += 1
            cand = str(parsed.get("verdict", "")).upper().strip()
            if cand in VALID_VERDICTS:
                pred = cand
            try:
                pred_score = int(float(parsed.get("risk_score")))
                score_errors.append(abs(pred_score - gold_score))
            except (TypeError, ValueError):
                pass
            action_text = str(parsed.get("safe_action", "")).lower()

        if pred == gold:
            correct += 1
        if pred in VALID_VERDICTS:
            confusion[gold][pred] += 1

        if gold == "SCAM":
            scam_total += 1
            if pred == "SCAM":
                scam_recalled += 1
            if "1930" in action_text or "cybercrime.gov.in" in action_text:
                helpline_ok += 1

        if gold == "SAFE":
            safe_total += 1
            if pred in ("SCAM", "SUSPICIOUS"):
                safe_false_pos += 1

        details.append({
            "id": row["id"],
            "language": row["language"],
            "gold": gold,
            "pred": pred or "INVALID",
            "gold_score": gold_score,
            "pred_score": pred_score,
            "correct": pred == gold,
            "raw_message": row["raw_message"],
        })

    # Macro F1 across 3 classes
    f1s = []
    for cls in VALID_VERDICTS:
        tp = confusion[cls][cls]
        fp = sum(confusion[g][cls] for g in VALID_VERDICTS if g != cls)
        fn = sum(confusion[cls][p] for p in VALID_VERDICTS if p != cls)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        f1s.append(f1)

    metrics = {
        "tag": tag,
        "total": total,
        "json_validity_rate": round(valid_json / total, 4),
        "verdict_accuracy": round(correct / total, 4),
        "macro_f1": round(sum(f1s) / len(f1s), 4),
        "scam_recall": round(scam_recalled / scam_total, 4) if scam_total else 0.0,
        "safe_false_positive_rate": round(safe_false_pos / safe_total, 4) if safe_total else 0.0,
        "helpline_compliance_rate": round(helpline_ok / scam_total, 4) if scam_total else 0.0,
        "risk_score_mae": round(sum(score_errors) / len(score_errors), 2) if score_errors else None,
        "confusion_matrix": confusion,
        "details": details,
    }
    return metrics


def plot_comparison(result_files: list[Path], out_path: Path) -> None:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("matplotlib/numpy not installed — skipping chart generation.")
        return

    loaded = [json.loads(p.read_text(encoding="utf-8")) for p in result_files]
    metric_keys = [
        ("verdict_accuracy", "Accuracy"),
        ("macro_f1", "Macro F1"),
        ("scam_recall", "SCAM Recall"),
        ("helpline_compliance_rate", "1930 Compliance"),
        ("json_validity_rate", "JSON Valid"),
    ]
    x = np.arange(len(metric_keys))
    width = 0.78 / max(1, len(loaded))

    fig, ax = plt.subplots(figsize=(10, 5.2))
    for i, res in enumerate(loaded):
        vals = [float(res.get(k, 0.0)) * 100 for k, _ in metric_keys]
        offset = (i - (len(loaded) - 1) / 2) * width
        bars = ax.bar(x + offset, vals, width, label=res["tag"])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.0f}%", ha="center", va="bottom", fontsize=8)

    ax.set_ylabel("Score (%)")
    ax.set_title("ShieldUPI-Indic — Held-Out Benchmark Comparison (20 English/Hinglish/Indic Cases)")
    ax.set_xticks(x)
    ax.set_xticklabels([label for _, label in metric_keys])
    ax.set_ylim(0, 112)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    print(f"Saved comparison chart -> {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["heuristic", "hosted", "hf", "compare"], required=True)
    parser.add_argument("--benchmark", default=str(DATA_DIR / "eval_benchmark.jsonl"))
    parser.add_argument("--tag", default="run")
    parser.add_argument("--model", default="", help="Hosted Adaption model ID for --mode hosted")
    parser.add_argument("--base-model", default="", help="Hugging Face base model ID for --mode hf")
    parser.add_argument("--adapter-dir", default="", help="Path to extracted LoRA adapter for --mode hf")
    parser.add_argument("--inputs", nargs="*", default=[], help="JSON result files for --mode compare")
    args = parser.parse_args()

    if args.mode == "compare":
        files = [Path(p) for p in args.inputs]
        if not files:
            print("ERROR: Pass --inputs <file1.json> <file2.json> ...", file=sys.stderr)
            sys.exit(1)
        plot_comparison(files, ARTIFACTS_DIR / "benchmark_comparison.png")
        return

    rows = load_benchmark(Path(args.benchmark))
    outputs: list[str] = []

    if args.mode == "heuristic":
        outputs = [heuristic_predict(r["raw_message"]) for r in rows]

    elif args.mode == "hosted":
        from adaption import Adaption

        key = os.getenv("ADAPTION_API_KEY", "").strip()
        if not key or key == "pt_live_your_key_here":
            print("ERROR: Set ADAPTION_API_KEY first.", file=sys.stderr)
            sys.exit(1)
        if not args.model:
            print("ERROR: Pass --model <hosted-model-id>.", file=sys.stderr)
            sys.exit(1)
        client = Adaption(api_key=key)
        for r in rows:
            resp = client.chat.completions.create(
                model=args.model,
                messages=[{"role": "user", "content": r["prompt"]}],
                temperature=0.0,
                max_tokens=400,
            )
            outputs.append(resp.choices[0].message.content or "")

    elif args.mode == "hf":
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if not args.base_model:
            print("ERROR: Pass --base-model <hf-model-id>.", file=sys.stderr)
            sys.exit(1)
        tok = AutoTokenizer.from_pretrained(args.base_model)
        mdl = AutoModelForCausalLM.from_pretrained(
            args.base_model,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else None,
        )
        if args.adapter_dir:
            from peft import PeftModel
            mdl = PeftModel.from_pretrained(mdl, args.adapter_dir)
        mdl.eval()
        for r in rows:
            inputs = tok(r["prompt"], return_tensors="pt").to(mdl.device)
            with torch.no_grad():
                gen = mdl.generate(**inputs, max_new_tokens=300, do_sample=False)
            text = tok.decode(gen[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
            outputs.append(text)

    metrics = score_predictions(rows, outputs, args.tag)
    out_file = ARTIFACTS_DIR / f"eval_{args.tag}.json"
    out_file.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== Evaluation Summary: {args.tag} ===")
    for k in [
        "total",
        "json_validity_rate",
        "verdict_accuracy",
        "macro_f1",
        "scam_recall",
        "safe_false_positive_rate",
        "helpline_compliance_rate",
        "risk_score_mae",
    ]:
        print(f"  {k:28s}: {metrics[k]}")
    print(f"Saved full results -> {out_file}")


if __name__ == "__main__":
    main()
