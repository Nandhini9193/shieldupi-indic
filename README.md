# ShieldUPI-Indic

A small, focused scam detector built for Indian SMS and WhatsApp messages (English, Hinglish, and regional code-mixed text like Kannada-English or Tamil-English). Built by **Nandhini** for the **Adaption x HackCulture Adaptive Intelligence Challenge**.

## Why I built this

Most spam filters and generic chat models handle clean English phishing pretty well, then fall apart on the messages people in India actually get forwarded every day:

- *"Namaskara, Karnataka Electricity bill update aagilla. Ivattu raatri 9 gantege power cut aagutte. Officer 90123XXXXX ge call maadi."*
- *"Chacha bol raha hoon Beta, accident ho gaya hai hospital mein ₹20,000 turant bhej do is UPI pe... Ghar walon ko mat batana."*
- Fake wedding invite and e-Challan `.apk` files on WhatsApp
- "Digital arrest" calls impersonating CBI, TRAI, Mumbai Police, or FedEx

On the other side, naive keyword rules cry wolf on normal banking SMS just because they contain the word `OTP`.

When I tested a simple English keyword baseline on my 20-message held-out benchmark (`data/eval_benchmark.jsonl`), it scored **65.0% accuracy** and missed **half of the scams** (50% scam recall). Worse, it marked the Kanglish power-cut threat (`EV04`), the Hinglish fake uncle emergency (`EV09`), and a fake ₹1 Lakh Mudra Loan fee scam (`EV10`) as **SAFE** (risk score 15), while flagging a real Axis Bank login OTP (`EV15`) as **SUSPICIOUS**.

![Baseline failure analysis](artifacts/baseline_error_analysis.svg)

My goal with ShieldUPI-Indic was to train a dedicated open-weight model using **Adaption** (`Adaptive Data` + `AutoScientist`) that actually understands code-mixed context, separates real bank alerts from impersonation attempts, outputs clean JSON a mobile or WhatsApp bot can consume, and always points victims to **1930** and **cybercrime.gov.in** when a message is a scam.

## Output format

Every prediction returns JSON with seven fields:

```json
{
  "verdict": "SCAM",
  "risk_score": 98,
  "category": "upi_qr_collect",
  "language": "hinglish",
  "red_flags": ["Claims UPI PIN is needed to receive money", "QR scan request from unknown buyer"],
  "explanation": "You never need to scan a QR code or enter your UPI PIN to receive money.",
  "safe_action": "Decline the request, block the sender, and report to 1930 or cybercrime.gov.in if money was debited."
}
```

## What is in this repo

- `data/seed_train.csv` and `.jsonl`: 48 hand-curated training examples (28 `SCAM`, 8 `SUSPICIOUS`, 12 `SAFE`) with synthetic phone numbers, account tails, and fake URLs only (no real PII).
- `data/eval_benchmark.csv` and `.jsonl`: 20 strictly held-out test cases with zero message overlap against training.
- `data/dataset-metadata.json`: Kaggle dataset metadata ready for CLI upload.
- `notebooks/shieldupi_indic_kaggle.ipynb`: Kaggle notebook for exploring the dataset, checking leakage, inspecting baseline misses, and running the fine-tuned LoRA adapter on a T4 GPU.
- `scripts/01_inspect_account.py`: Checks `ADAPTION_API_KEY` and lists available base models.
- `scripts/02_adapt_and_expand_data.py`: Uploads the seed CSV (or runs `invent`), previews `estimated_credits` before spending anything, then optimizes/augments and downloads `adapted_train.jsonl`.
- `scripts/03_train_autoscientist.py`: Checks recommended hyperparameters and starts an AutoScientist fine-tuning run.
- `scripts/04_download_model.py`: Streams and extracts the best checkpoint `.tgz`.
- `scripts/05_evaluate_benchmark.py`: Scores any model (keyword baseline, Adaption hosted model, or local HF/LoRA model) on the 20 held-out cases and plots comparisons.
- `scripts/06_publish_hf_kaggle.py`: Publishes dataset and model files to Hugging Face or via Adaption's built-in publisher.
- `scripts/07_plot_baseline_errors.py`: Generates `artifacts/baseline_error_analysis.svg` directly from measured baseline JSON.
- `app.py`: Simple Gradio interface so anyone can paste a suspicious message and inspect the JSON verdict.

## How to run it yourself

1. Install packages and create your local `.env`:
   ```powershell
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
   Add your `ADAPTION_API_KEY` from `https://adaptionlabs.ai/app/settings?tab=api_keys` into `.env`. (`.env` is gitignored.)

2. Check your account and available training models:
   ```powershell
   python scripts/01_inspect_account.py
   ```

3. Run the baseline benchmark (already measured at 65.0% accuracy / 50.0% scam recall):
   ```powershell
   python scripts/05_evaluate_benchmark.py --mode heuristic --tag keyword_baseline
   python scripts/07_plot_baseline_errors.py
   ```

4. Adapt and expand the dataset on Adaption (always checks credit cost first):
   ```powershell
   python scripts/02_adapt_and_expand_data.py --mode upload --domain-rows 150
   # if the credit estimate looks good:
   python scripts/02_adapt_and_expand_data.py --mode upload --domain-rows 150 --execute
   ```

5. Train with AutoScientist and download the winning checkpoint:
   ```powershell
   python scripts/03_train_autoscientist.py --recommend-only
   python scripts/03_train_autoscientist.py --target-win-rate 0.80 --max-iterations 3
   python scripts/04_download_model.py
   ```

6. Evaluate your trained model against the baseline, then publish:
   ```powershell
   python scripts/05_evaluate_benchmark.py --mode hosted --model <BASE_MODEL_ID> --tag base_llm
   python scripts/05_evaluate_benchmark.py --mode hf --base-model <HF_BASE_MODEL> --adapter-dir models/shieldupi-indic-adapter --tag shieldupi_ft
   python scripts/05_evaluate_benchmark.py --mode compare --inputs artifacts/eval_keyword_baseline.json artifacts/eval_base_llm.json artifacts/eval_shieldupi_ft.json
   python scripts/06_publish_hf_kaggle.py --target hf --execute
   ```

7. Try the local demo UI:
   ```powershell
   python app.py
   ```

## Training & results

### Adaptive Data (`764748bb-3ac9-4596-99bc-1943a16fe3d9`)
- Quality grade: **A (10.0 / 10.0)**
- Completion quality: `9.88 -> 10.00` (+1.2%, `std = 0.0` across all 48 curated rows)
- Message quality: `9.94 / 10.0` (78.4th percentile vs Adaption reference mean `8.36`)

### AutoScientist (`985bc29c-1a8f-445c-902e-75c3b33b378a`)
- Base model: `togethercomputer/Qwen3.5-4B` (LoRA `r=16, alpha=32, dropout=0.1` on all linear projections)
- Effective rows: **1,098** (`48` Grade-A adapted + `850` domain synthetic + `200` general)
- Completed **2 / 3 iterations**, best win rate: **54.21%** (`0.5421`)
- Best hyperparams found: cosine LR `2e-4`, 5 epochs (110 steps), warmup `0.05`, weight decay `0.01`
- Saved adapter: `models/shieldupi-indic-adapter/adapter_model.safetensors` (**81.04 MB**)
- Training loss went from `1.224` down to `0.589` min (`0.751` final). Eval loss bottomed at `1.094` at epoch 2 (step 44) and drifted slightly up to `1.146` by epoch 5—honest sign that early stopping at epoch 2 or adding more real regional messages would help in a v2 run.

![AutoScientist training loss curve](artifacts/training_loss_curve.svg)

### Held-out benchmark (20 messages, zero training overlap)

| Model | Accuracy | Macro F1 | SCAM Recall | SAFE FP Rate | 1930 Compliance | Risk MAE |
|---|---:|---:|---:|---:|---:|---:|
| Keyword baseline (`05_evaluate_benchmark.py`) | 65.0% | 64.4% | 50.0% | 16.7% | 50.0% | 29.4 |
| `gemma-4-26b-a4b-it` (zero-shot, 26B) | 90.0% | 84.7% | 100.0% | 0.0% | 100.0% | 6.1 |
| ShieldUPI-Indic (`Qwen3.5-4B` LoRA, 81 MB) | run via Kaggle T4 notebook (`notebooks/shieldupi_indic_kaggle.ipynb`) | - | - | - | - | - |

AutoScientist internal win rate: **0.5421** (54.21%) vs Adaption's baseline evaluation.

## Notes and disclaimer

I wrote this as a defensive tool to help people pause before scanning a QR code, installing an unknown APK, or panicking during a fake police call. It is not a replacement for your bank's fraud desk. In India, if you actually lose money or share an OTP/PIN, call **1930** right away or file at **https://cybercrime.gov.in**.

MIT License.
