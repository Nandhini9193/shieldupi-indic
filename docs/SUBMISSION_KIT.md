# HackCulture Submission Notes & Post Drafts

These are written in plain, natural language so your submission reads like something you actually built and tested yourself. Just replace the `<...>` placeholders once you push to GitHub, Hugging Face, and Kaggle.

---

## 1. HackCulture Form Fields

**Project Title**
`ShieldUPI-Indic: Detecting Hinglish & Indic UPI Scams`

**Briefly describe your idea**
> A lot of payment scams in India don't look like textbook English phishing. They show up in Hinglish or Kannada/Tamil/Telugu code-mix (like QR-to-receive messages, fake power cut warnings, wedding invite APKs, or fake police "digital arrest" video calls), while basic spam rules still end up flagging real bank OTP messages just for containing the word OTP.
>
> I put together a curated dataset of synthetic Indian SMS/WhatsApp messages covering real scam patterns and genuine banking alerts, tested a simple keyword baseline (which only caught 50% of scams on my held-out 20-case benchmark and missed regional/emotional scams completely), and used Adaption's Adaptive Data + AutoScientist to fine-tune an open-weight model that returns structured JSON: verdict (SCAM / SUSPICIOUS / SAFE), risk score, red flags, a short explanation, and clear next steps including 1930 and cybercrime.gov.in.
>
> Everything is released openly: the seed and adapted datasets, held-out benchmark, Kaggle notebook, model adapter, evaluation script, and a simple Gradio demo.

**Theme**
Pick the closest option in the HackCulture dropdown (usually Cybersecurity / AI Safety / FinTech / Multilingual AI / Open Source).

**Links to paste after publishing**
- GitHub repo: `https://github.com/Nandhini9193/shieldupi-indic`
- Hugging Face dataset: `https://huggingface.co/datasets/Nandhini9193/shieldupi-indic-dataset`
- Hugging Face model: `https://huggingface.co/Nandhini9193/shieldupi-indic`
- Kaggle dataset: `https://www.kaggle.com/datasets/nandhini9193/shieldupi-indic`

---

## 2. LinkedIn Post Draft (natural tone, no hype)

> Built a small open-weight project for the Adaption x HackCulture Adaptive Intelligence Challenge: **ShieldUPI-Indic**.
>
> I wanted to test something closer to messages people around me actually receive: Hinglish OLX QR scams, fake Karnataka electricity disconnection texts, wedding invite APKs, and "digital arrest" calls, mixed with normal bank OTP and UPI debit alerts.
>
> When I ran a quick English keyword baseline on my 20-message held-out test set, it caught only half the scams. It marked a Kannada-English power cut scam and a Hinglish fake uncle emergency message as safe, and flagged a real Axis Bank OTP as suspicious.
>
> Using Adaption, I refined and expanded the dataset with Adaptive Data and trained a custom adapter with AutoScientist that outputs clean JSON with the verdict, risk score, red flags, and 1930 / cybercrime.gov.in reporting guidance.
>
> Sharing the code, dataset, Kaggle notebook, and model openly here:
> GitHub: https://github.com/Nandhini9193/shieldupi-indic
> Hugging Face: https://huggingface.co/Nandhini9193/shieldupi-indic
> Kaggle: https://www.kaggle.com/datasets/nandhini9193/shieldupi-indic
>
> Thanks to @Adaption and @HackCulture for putting this challenge together. Would love feedback on what regional scam patterns I should add next.
>
> #AI #CyberSafety #India #UPI #OpenSource #Adaption #HackCulture

---

## 3. Quick Final Checklist Before Submitting

- [ ] Added your `ADAPTION_API_KEY` to `.env` (never committed!)
- [ ] Ran `01_inspect_account.py`
- [ ] Ran `02_adapt_and_expand_data.py --mode upload --domain-rows 150` (checked credits) and then with `--execute`
- [ ] Ran `03_train_autoscientist.py` and waited for `succeeded`
- [ ] Downloaded adapter with `04_download_model.py`
- [ ] Updated the two "pending live run" rows in `README.md` and `docs/MODEL_CARD.md` with your real evaluation numbers
- [ ] Uploaded dataset + adapter publicly on Hugging Face (`06_publish_hf_kaggle.py --target hf --execute`)
- [ ] Uploaded `data/` + `notebooks/shieldupi_indic_kaggle.ipynb` on Kaggle (replace `REPLACE_WITH_KAGGLE_USERNAME` in `data/dataset-metadata.json` first)
- [ ] Pushed repo to a public GitHub repo
- [ ] Posted on LinkedIn tagging Adaption (optional, good for visibility/weekly challenge)
- [ ] Clicked Submit on HackCulture before Dec 19, 2026, 11:59 PM
