---
language:
  - en
  - hi
  - ta
  - te
  - kn
task_categories:
  - text-classification
  - text-generation
tags:
  - scam-detection
  - upi
  - phishing
  - hinglish
  - india
  - adaption
license: mit
---

# ShieldUPI-Indic Dataset

A small, practical instruction-tuning dataset I created for testing and training models on Indian payment, KYC, APK malware, and digital arrest scams in English, Hinglish, and regional code-mixed SMS/WhatsApp text.

## What's inside

- `seed_train.jsonl` / `seed_train.csv`: 48 curated training rows (28 `SCAM`, 8 `SUSPICIOUS`, 12 `SAFE`).
  - Languages: 33 English, 13 Hinglish, 2 Indic code-mix (Tamil/Telugu).
- `eval_benchmark.jsonl` / `eval_benchmark.csv`: 20 held-out test rows (10 `SCAM`, 4 `SUSPICIOUS`, 6 `SAFE`).
  - Languages: 14 English, 5 Hinglish, 1 Kannada-English (`indic_mix`).
  - Checked by script to guarantee zero message overlap with `seed_train`.
- `adapted_train.jsonl`: **48 rows** refined by Adaption Adaptive Data (Dataset ID `764748bb-3ac9-4596-99bc-1943a16fe3d9`).
  - Adaption Quality Grade: **A (`10.0 / 10.0`)**
  - Completion quality improved from `9.88` to **`10.00`** (`+1.2%`, `std = 0.0`)
  - Message quality: `9.94 / 10.0` (78.4th percentile vs Adaption reference mean `8.36`)
- `augmented_1098_train.jsonl`: **1,098 rows** (`9.18 MB`) exported from Adaption (`edab8712-68d4-45ef-9562-a8816334f16a`) — the exact training set used by AutoScientist (`48` Grade-A adapted + `850` domain synthetic + `200` general).

## Columns

- `id`: row ID (`TR01`-`TR48`, `EV01`-`EV20`)
- `prompt`: system instructions + message text
- `completion`: JSON string with `verdict`, `risk_score`, `category`, `language`, `red_flags`, `explanation`, and `safe_action`
- `raw_message`, `verdict`, `risk_score`, `category`, `language`: flat columns for quick EDA in pandas or Kaggle

## Privacy note

Every phone number, masked account number, PNR, UPI ID, and URL in this dataset is made up for defensive testing. There is no real user data here.
