---
language:
  - en
  - hi
  - ta
  - te
  - kn
tags:
  - scam-detection
  - phishing
  - upi
  - india
  - hinglish
  - cyber-safety
  - adaption
  - autoscientist
  - lora
license: mit
---

# ShieldUPI-Indic

I fine-tuned **ShieldUPI-Indic** using **Adaption** (`Adaptive Data` + `AutoScientist`) to classify Indian SMS and WhatsApp messages as `SCAM`, `SUSPICIOUS`, or `SAFE` across English, Hinglish, and regional Indic code-mixed text (written in Latin script).

Instead of returning a vague paragraph, the model responds with structured JSON containing `verdict`, `risk_score`, `category`, `language`, `red_flags`, `explanation`, and `safe_action` (always reminding users about **1930** and **cybercrime.gov.in** on scam verdicts).

## Why this exists

Simple rule-based filters miss scams that rely on polite tone, regional phrasing, or emotional urgency. On my held-out 20-message test set, a basic English keyword baseline only got **50% scam recall** and completely missed a Kannada-English power cut threat (`EV04`), a Hinglish fake uncle emergency message (`EV09`), and a fake Mudra Loan fee message (`EV10`), while falsely flagging a legitimate Axis Bank login OTP (`EV15`) as suspicious.

## Training setup

- **Seed dataset:** 48 curated examples (`seed_train.jsonl`) expanded/refined through Adaption Adaptive Data.
- **Training tool:** Adaption AutoScientist (instruction tuning, automated hyperparameter search).
- **Base model:** *(insert exact model ID printed in `artifacts/autoscientist_run.json`)*
- **Saved format:** LoRA adapter (`adapter_config.json`, `adapter_model.safetensors`) and tokenizer files.

## Held-out benchmark (20 cases, zero overlap with training)

| Model | Accuracy | Macro F1 | SCAM Recall | SAFE FP Rate | 1930 Compliance | Risk MAE |
|---|---:|---:|---:|---:|---:|---:|
| Keyword baseline | 65.0% | 64.4% | 50.0% | 16.7% | 50.0% | 29.4 |
| Base LLM (zero-shot) | *(fill after live run)* | - | - | - | - | - |
| ShieldUPI-Indic (FT) | *(fill after live run)* | - | - | - | - | - |

## Limitations

- This is a defensive helper, not a legal or bank-grade fraud decision engine.
- Right now the dataset covers English, Hinglish, and Latin-script Tamil/Telugu/Kannada phrases. Native scripts (Devanagari, Kannada, Tamil, Telugu) are a natural next step.
- Synthetic phone numbers and URLs are used throughout training and eval.

If you suspect real financial fraud in India, call **1930** or report at **https://cybercrime.gov.in**.
