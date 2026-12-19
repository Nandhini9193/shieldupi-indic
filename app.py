"""Interactive Gradio demo for ShieldUPI-Indic.

Run:
    python app.py

Uses the downloaded fine-tuned LoRA checkpoint if present; otherwise falls back
to the transparent heuristic baseline with a clear UI notice.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_seed_data import SYSTEM_PROMPT  # noqa: E402
from importlib import import_module  # noqa: E402

eval_mod = import_module("05_evaluate_benchmark")

ADAPTER_DIR = ROOT / "models" / "shieldupi-indic-adapter"
BASE_MODEL = os.getenv("BASE_MODEL_ID", "")

EXAMPLES = [
    ["OLX buyer here. Maine ₹12,500 advance send kar diya hai. QR scan karke UPI PIN daalo aur paise receive karo."],
    ["TRAI Urgent: Aapke Aadhaar se 4 scam SIM nikle hain aur Mumbai Police FIR darj ho gayi hai. Video call par clearance lo."],
    ["Namaskara, Karnataka Electricity bill update aagilla. Ivattu raatri 9 gantege power cut aagutte. Officer 90123XXXXX ge call maadi."],
    ["123456 is your OTP for HDFC Bank transaction of INR 1,450.00 at SWIGGY. Valid for 5 mins. Do NOT share this OTP with anyone -HDFCBK"],
    ["BESCOM: Electricity bill for RR No. 987654321 for Dec 2026 is Rs. 1,140. Due date: 31-12-26. Pay via official BESCOM app."],
]


def analyze_message(message: str) -> tuple[str, str]:
    msg = (message or "").strip()
    if not msg:
        return "Please paste an SMS, WhatsApp, or email message to analyze.", "{}"

    # If a local fine-tuned model is configured, run real inference
    if BASE_MODEL and ADAPTER_DIR.exists() and any(ADAPTER_DIR.iterdir()):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        prompt = f'{SYSTEM_PROMPT}\n\nMessage to analyze:\n"""{msg}"""'
        tok = AutoTokenizer.from_pretrained(BASE_MODEL)
        mdl = AutoModelForCausalLM.from_pretrained(
            BASE_MODEL,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
            device_map="auto" if torch.cuda.is_available() else None,
        )
        mdl = PeftModel.from_pretrained(mdl, str(ADAPTER_DIR))
        mdl.eval()
        inputs = tok(prompt, return_tensors="pt").to(mdl.device)
        with torch.no_grad():
            out = mdl.generate(**inputs, max_new_tokens=300, do_sample=False)
        raw = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        mode_label = f"Fine-tuned ShieldUPI-Indic ({BASE_MODEL} + LoRA)"
    else:
        raw = eval_mod.heuristic_predict(msg)
        mode_label = "Preview Heuristic Mode (set BASE_MODEL_ID & download adapter for model inference)"

    parsed = eval_mod.extract_json(raw) or {"verdict": "INVALID", "raw": raw}
    verdict = parsed.get("verdict", "UNKNOWN")
    risk = parsed.get("risk_score", "?")
    badge = {"SCAM": "🚨 SCAM", "SUSPICIOUS": "⚠️ SUSPICIOUS", "SAFE": "✅ SAFE"}.get(verdict, verdict)
    flags = parsed.get("red_flags", [])
    flag_md = "\n".join(f"- {f}" for f in flags) if flags else "- None detected"

    summary = (
        f"### {badge} — Risk Score: {risk}/100\n"
        f"**Mode:** {mode_label}\n\n"
        f"**Category:** `{parsed.get('category', 'n/a')}` | **Language:** `{parsed.get('language', 'n/a')}`\n\n"
        f"**Explanation:** {parsed.get('explanation', '')}\n\n"
        f"**Red Flags:**\n{flag_md}\n\n"
        f"**Recommended Safe Action:** {parsed.get('safe_action', '')}"
    )
    return summary, json.dumps(parsed, indent=2, ensure_ascii=False)


def build_ui():
    import gradio as gr

    with gr.Blocks(title="ShieldUPI-Indic") as demo:
        gr.Markdown(
            "# 🛡️ ShieldUPI-Indic\n"
            "**Multilingual Indian UPI, Banking & Digital Arrest Scam Detector** — "
            "built for the **Adaption × HackCulture Adaptive Intelligence Challenge**."
        )
        msg_in = gr.Textbox(
            label="Paste SMS / WhatsApp / Email Message (English, Hinglish, or Indic code-mix)",
            lines=4,
            placeholder="e.g., OLX buyer here. QR scan karke UPI PIN daalo...",
        )
        btn = gr.Button("Analyze Message", variant="primary")
        md_out = gr.Markdown(label="Safety Analysis")
        json_out = gr.Code(label="Structured JSON Output", language="json")
        btn.click(analyze_message, inputs=msg_in, outputs=[md_out, json_out])
        gr.Examples(examples=EXAMPLES, inputs=msg_in)
    return demo


if __name__ == "__main__":
    build_ui().launch()
