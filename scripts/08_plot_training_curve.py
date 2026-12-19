"""Generate a clean SVG training and eval loss curve from trainer_state.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "models" / "shieldupi-indic-adapter" / "trainer_state.json"
OUT = ROOT / "artifacts" / "training_loss_curve.svg"


def main() -> None:
    ts = json.loads(STATE.read_text(encoding="utf-8"))
    train_pts = [(h["step"], h["loss"]) for h in ts["log_history"] if "loss" in h]
    eval_pts = [(h["step"], h["eval_loss"]) for h in ts["log_history"] if "eval_loss" in h]

    w, h = 880, 380
    pad_l, pad_r, pad_t, pad_b = 70, 40, 78, 56
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    max_step = max(p[0] for p in train_pts)
    all_y = [p[1] for p in train_pts] + [p[1] for p in eval_pts]
    y_min = max(0.0, min(all_y) - 0.1)
    y_max = max(all_y) + 0.1

    def sx(step: float) -> float:
        return pad_l + (step / max_step) * pw

    def sy(val: float) -> float:
        return pad_t + ph - ((val - y_min) / (y_max - y_min)) * ph

    tr_path = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in train_pts)
    ev_path = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in eval_pts)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Segoe UI, Arial, sans-serif">',
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="10"/>',
        '<text x="40" y="38" font-size="19" font-weight="700" fill="#0f172a">AutoScientist Training Curve — ShieldUPI-Indic (Qwen3.5-4B LoRA)</text>',
        '<text x="40" y="59" font-size="12" fill="#475569">Run 985bc29c • 110 steps / 5 epochs • Best win rate: 54.2% • Train loss: 1.224 → 0.589 (min) | Best eval loss: 1.094 (ep 2)</text>',
    ]

    # Grid lines
    for i in range(5):
        val = y_min + (y_max - y_min) * (i / 4)
        yy = sy(val)
        lines.append(f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{pad_l - 10}" y="{yy + 4:.1f}" font-size="11" fill="#64748b" text-anchor="end">{val:.2f}</text>')

    for ep in range(1, 6):
        step = ep * 22
        xx = sx(step)
        lines.append(f'<line x1="{xx:.1f}" y1="{pad_t}" x2="{xx:.1f}" y2="{pad_t + ph}" stroke="#f1f5f9" stroke-width="1" stroke-dasharray="4 4"/>')
        lines.append(f'<text x="{xx:.1f}" y="{pad_t + ph + 20}" font-size="11" fill="#64748b" text-anchor="middle">Ep {ep} ({step})</text>')

    # Train & Eval curves
    lines.append(f'<polyline fill="none" stroke="#2563eb" stroke-width="2" points="{tr_path}"/>')
    lines.append(f'<polyline fill="none" stroke="#dc2626" stroke-width="2.5" points="{ev_path}"/>')
    for x, y in eval_pts:
        lines.append(f'<circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="4.5" fill="#dc2626" stroke="#ffffff" stroke-width="1.5"/>')
        lines.append(f'<text x="{sx(x):.1f}" y="{sy(y) - 10:.1f}" font-size="10.5" font-weight="600" fill="#991b1b" text-anchor="middle">{y:.3f}</text>')

    # Legend
    lines.extend([
        '<line x1="650" y1="95" x2="676" y2="95" stroke="#2563eb" stroke-width="2.5"/>',
        '<text x="682" y="99" font-size="11.5" fill="#1e293b">Train loss</text>',
        '<line x1="748" y1="95" x2="774" y2="95" stroke="#dc2626" stroke-width="2.5"/>',
        '<text x="780" y="99" font-size="11.5" fill="#1e293b">Eval loss</text>',
        f'<text x="{pad_l}" y="{h - 14}" font-size="10.5" fill="#64748b">Source: models/shieldupi-indic-adapter/trainer_state.json (Adaption AutoScientist)</text>',
        '</svg>',
    ])

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved -> {OUT}")


if __name__ == "__main__":
    main()
