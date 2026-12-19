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

- **Seed dataset:** 48 curated examples (`seed_train.jsonl`) refined through Adaption Adaptive Data (`764748bb-3ac9-4596-99bc-1943a16fe3d9`, Grade A `10.0 / 10.0`).
- **AutoScientist run:** `985bc29c-1a8f-445c-902e-75c3b33b378a` (1,098 effective rows: 48 adapted + 850 domain + 200 general).
- **Base model:** `togethercomputer/Qwen3.5-4B`
- **Adapter config:** LoRA (`r=16`, `alpha=32`, `dropout=0.1`, modules: `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj`).
- **Training curve:** 110 steps / 5 epochs, cosine LR `2e-4`, train loss `1.224 -> 0.589` (min), best eval loss `1.094` at epoch 2 (`1.146` at epoch 5).
- **Internal AutoScientist win rate:** **0.5421** (54.21%).
- **Saved format:** `adapter_config.json`, `adapter_model.safetensors` (**81.04 MB**), tokenizer & chat template.

## Held-out benchmark (20 cases, zero overlap with training)

| Model | Accuracy | Macro F1 | SCAM Recall | SAFE FP Rate | 1930 Compliance | Risk MAE |
|---|---:|---:|---:|---:|---:|---:|
| Keyword baseline | 65.0% | 64.4% | 50.0% | 16.7% | 50.0% | 29.4 |
| `gemma-4-26b-a4b-it` (zero-shot, 26B) | 90.0% | 84.7% | 100.0% | 0.0% | 100.0% | 6.1 |
| ShieldUPI-Indic (`Qwen3.5-4B` LoRA) | *(run Kaggle T4 inference cell in notebook)* | - | - | - | - | - |

## Limitations

- This is a defensive helper, not a legal or bank-grade fraud decision engine.
- Right now the dataset covers English, Hinglish, and Latin-script Tamil/Telugu/Kannada phrases. Native scripts (Devanagari, Kannada, Tamil, Telugu) are a natural next step.
- Synthetic phone numbers and URLs are used throughout training and eval.

If you suspect real financial fraud in India, call **1930** or report at **https://cybercrime.gov.in**.
