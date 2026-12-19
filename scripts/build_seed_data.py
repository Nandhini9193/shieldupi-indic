"""Generate curated English + Hinglish + Indic code-mixed seed training data
and a strictly held-out evaluation benchmark for ShieldUPI-Indic.

Run:
    python scripts/build_seed_data.py
Outputs:
    data/seed_train.jsonl      (48 examples for Adaptive Data refinement/expansion)
    data/seed_train.csv        (CSV copy for easy web-UI upload or Kaggle)
    data/eval_benchmark.jsonl  (20 held-out examples — never fed into training)
    data/eval_benchmark.csv    (CSV copy for inspection/Kaggle)
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
    "You are ShieldUPI-Indic, a specialized Indian payment and cyber-safety "
    "analyst. Analyze the incoming SMS, WhatsApp, or email message (English, "
    "Hinglish, or Indic code-mixed) and respond ONLY with a valid JSON object "
    "containing these exact keys: "
    '"verdict" ("SCAM" | "SUSPICIOUS" | "SAFE"), '
    '"risk_score" (integer 0-100), '
    '"category" (short snake_case label), '
    '"language" ("english" | "hinglish" | "indic_mix"), '
    '"red_flags" (list of concise strings), '
    '"explanation" (1-2 clear sentences), '
    '"safe_action" (concrete next steps; for SCAM include 1930 / cybercrime.gov.in).'
)


def make_row(
    row_id: str,
    message: str,
    verdict: str,
    risk_score: int,
    category: str,
    language: str,
    red_flags: list[str],
    explanation: str,
    safe_action: str,
) -> dict:
    completion_obj = {
        "verdict": verdict,
        "risk_score": risk_score,
        "category": category,
        "language": language,
        "red_flags": red_flags,
        "explanation": explanation,
        "safe_action": safe_action,
    }
    prompt = f"{SYSTEM_PROMPT}\n\nMessage to analyze:\n\"\"\"{message}\"\"\""
    return {
        "id": row_id,
        "prompt": prompt,
        "completion": json.dumps(completion_obj, ensure_ascii=False),
        "raw_message": message,
        "verdict": verdict,
        "risk_score": risk_score,
        "category": category,
        "language": language,
    }


SEED_TRAIN = [
    # --- SCAM: UPI Collect / QR scams (6) ---
    make_row(
        "TR01",
        "OLX buyer here. Maine ₹12,500 advance send kar diya hai. QR scan karke UPI PIN daalo aur paise receive karo.",
        "SCAM", 98, "upi_qr_collect", "hinglish",
        ["Claims UPI PIN is needed to receive money", "QR scan request from unknown buyer", "OLX marketplace payment lure"],
        "You never need to scan a QR code or enter your UPI PIN to receive money. Entering the PIN authorizes a debit from your account.",
        "Decline the request, do not scan the QR or enter your UPI PIN, block the sender on OLX/WhatsApp, and report to 1930 or cybercrime.gov.in if money was debited.",
    ),
    make_row(
        "TR02",
        "Congrats! You won ₹5,000 GPay scratch cashback. Accept the ₹5,000 collect request in your UPI app within 10 mins to credit.",
        "SCAM", 97, "upi_cashback_collect", "english",
        ["Fake cashback prize", "Collect request framed as credit", "Artificial 10-minute urgency"],
        "Legitimate cashback is credited automatically and never arrives as a collect request. Approving it will deduct ₹5,000 from your bank account.",
        "Reject the collect request immediately, do not share OTP/PIN, and report the sender via your UPI app and cybercrime.gov.in / 1930.",
    ),
    make_row(
        "TR03",
        "Sir army officer speaking, shifting to Bengaluru. Advance ₹25,000 rent transfer kar raha hoon. ₹1 test QR bheja hai, pin enter kijiye.",
        "SCAM", 96, "army_impersonation_qr", "hinglish",
        ["Impersonates army officer for trust", "₹1 test QR trick to receive rent", "Asks to enter UPI PIN"],
        "This is a classic rental marketplace fraud where scammers pose as army personnel to trick victims into authorizing UPI debits via QR codes.",
        "Stop all contact, never scan their QR or enter your UPI PIN, verify tenants in person, and report suspected fraud at 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR04",
        "Buyer paid ₹8,000 via PhonePe business link. Open https://phonepe-refund-claim.xyz and enter UPI PIN to unlock payment.",
        "SCAM", 99, "phishing_upi_link", "english",
        ["Lookalike unofficial domain (.xyz)", "Asks for UPI PIN on a webpage", "Fake payment unlock claim"],
        "PhonePe never asks users to open a third-party link or enter a UPI PIN in a browser to receive funds.",
        "Do not open the link or enter credentials. Block the sender and report the phishing URL on cybercrime.gov.in or call 1930 if affected.",
    ),
    make_row(
        "TR05",
        "Anna refund ₹1,200 pending irukku. PhonePe request accept panni PIN podunga, udane credit aagum.",
        "SCAM", 97, "upi_refund_collect", "indic_mix",
        ["Refund claimed via collect request", "Asks to enter UPI PIN to receive credit", "Urgent credit promise"],
        "Genuine refunds are automatically credited back to the original payment method without accepting a UPI request or entering a PIN.",
        "Decline the UPI request immediately, verify refund status only inside the official shopping app, and report fraud attempts to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR06",
        "Your Flipkart refund of ₹2,499 failed. Tap http://fk-instant-refund.in and verify debit card CVV + UPI ID for instant transfer.",
        "SCAM", 99, "phishing_refund_link", "english",
        ["Suspicious non-official URL", "Requests debit card CVV", "Fake failed refund urgency"],
        "E-commerce platforms never ask for your card CVV or external links to process refunds.",
        "Do not click the link or share CVV/OTP. Check order status only in the official Flipkart app and report fraud via 1930 or cybercrime.gov.in.",
    ),
    # --- SCAM: Fake KYC / Account Block (5) ---
    make_row(
        "TR07",
        "Dear SBI user, your YONO account will be blocked today due to expired PAN KYC. Update immediately: http://sbi-kyc-update-alert.top",
        "SCAM", 99, "fake_kyc_phishing", "english",
        ["Threatens same-day account block", "Unofficial .top domain impersonating SBI", "Generic greeting 'Dear SBI user'"],
        "Banks never send account-blocking threats with third-party .top links to update PAN or KYC.",
        "Do not click the link. Verify KYC status only inside the official YONO SBI app or by visiting your branch; report phishing to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR08",
        "Aapka HDFC NetBanking band ho jayega aaj raat 9 baje. Abhi KYC verify karein is number par call karke: 98765XXXXX.",
        "SCAM", 96, "fake_kyc_vishing", "hinglish",
        ["Countdown threat (tonight 9 PM)", "Personal mobile number instead of official bank helpline", "Urgent KYC verification prompt"],
        "Scammers use fake blocking deadlines to scare customers into calling fraudulent mobile numbers and revealing OTPs.",
        "Do not call the number in the SMS. Contact HDFC only using the official number on the back of your card or official website, and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR09",
        "ICICI ALERT: Your FASTag wallet is suspended. Recharge & reactivate KYC at bit.ly/fastag-kyc-now within 2 hrs to avoid ₹500 penalty.",
        "SCAM", 95, "shortened_link_kyc", "english",
        ["Shortened bit.ly URL hiding destination", "2-hour suspension and penalty threat", "Urgent KYC demand"],
        "Shortened links paired with imminent penalties are strongly indicative of phishing targeting payment credentials.",
        "Do not click the bit.ly link. Open your official bank/FASTag app directly to check status, and report fraud at 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR10",
        "SIM CARD BLOCK ALERT: Your Jio/Airtel SIM will deactivate in 24 hours due to incomplete e-KYC. Call executive 80123XXXXX now.",
        "SCAM", 95, "sim_kyc_vishing", "english",
        ["Threatens SIM deactivation in 24 hours", "Uses personal 10-digit mobile number", "Targets multiple carriers generically (Jio/Airtel)"],
        "Telecom operators know which carrier you use and never ask you to call a random personal mobile number for e-KYC.",
        "Ignore and block the number. Confirm SIM status in the official MyJio/Airtel Thanks app and report suspicious numbers to 1930 or cybercrime.gov.in (Chakshu).",
    ),
    make_row(
        "TR11",
        "Mee Axis Bank card limit ₹2,00,000 approved, KYC expire ayindi. Link open chesi OTP cheppandi: axis-verify-in.site",
        "SCAM", 99, "fake_kyc_otp", "indic_mix",
        ["Explicitly asks to share OTP", "Unofficial .site domain", "Lure of ₹2L card limit with KYC expiry"],
        "No bank ever asks you to open an external .site link or share an OTP over message or call.",
        "Never share your OTP. Delete the message, check your official Axis app, and report the fraud attempt to 1930 or cybercrime.gov.in.",
    ),
    # --- SCAM: Digital Arrest / Law Enforcement Threats (5) ---
    make_row(
        "TR12",
        "FedEx Customs Notice: Illegal parcel with MDMA & 5 passports found in your name. Stay on Skype video call for CBI verification or face immediate arrest.",
        "SCAM", 100, "digital_arrest", "english",
        ["Claims illegal drugs/passports in parcel", "Demands Skype video interrogation", "Threatens immediate arrest"],
        "Indian law enforcement agencies never conduct interrogations or 'digital arrests' over Skype, WhatsApp, or phone calls.",
        "Disconnect immediately and do not transfer any money for 'verification'. Report this call/message right away at 1930 and cybercrime.gov.in.",
    ),
    make_row(
        "TR13",
        "TRAI Urgent: Aapke Aadhaar se 4 scam SIM nikle hain aur Mumbai Police FIR darj ho gayi hai. Abhi video call par clearance lo warna account freeze.",
        "SCAM", 100, "digital_arrest", "hinglish",
        ["Impersonates TRAI and Mumbai Police", "Threatens FIR and bank freeze", "Pushes victim onto video call"],
        "This is a classic 'digital arrest' scam designed to panic victims into transferring savings to fraudsters' 'safe accounts'.",
        "Hang up immediately, do not share Aadhaar/bank details or transfer funds, and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR14",
        "Supreme Court Enforcement Notice: Money laundering case linked to your PAN. Deposit ₹85,000 refundable RBI security amount to clear warrant within 3 hours.",
        "SCAM", 100, "digital_arrest_extortion", "english",
        ["Impersonates Supreme Court / RBI", "Demands 'refundable security deposit'", "3-hour arrest warrant threat"],
        "Neither courts nor the RBI ever ask citizens to transfer money to clear criminal warrants or prove innocence.",
        "Do not transfer any money. Save screenshots/call logs and immediately report to 1930 or cybercrime.gov.in (and your local police station if needed).",
    ),
    make_row(
        "TR15",
        "Mumbai Customs parcel held at airport. Press 1 to speak with narcotics officer immediately, failing which non-bailable warrant issued.",
        "SCAM", 98, "digital_arrest_ivr", "english",
        ["Robocall-style 'Press 1' scare tactic", "Claims narcotics parcel held", "Threatens non-bailable warrant"],
        "Automated threats about narcotics parcels and non-bailable warrants are impersonation scams aimed at extracting money or personal data.",
        "End the call/ignore the message, do not press any keys or pay fees, and report the number to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR16",
        "Sir aapka HDFC account illegal hawala transaction mein mila hai. Officer ko verification ke liye account balance safe RBI escrow UPI par transfer karo.",
        "SCAM", 100, "digital_arrest_extortion", "hinglish",
        ["Claims account linked to hawala", "Asks to transfer full balance to 'RBI escrow UPI'", "High-pressure authority impersonation"],
        "There is no such thing as an RBI escrow UPI account for clearing police investigations; any transfer goes directly to scammers.",
        "Never transfer money. Stop replying, block the number, and report immediately at 1930 or cybercrime.gov.in.",
    ),
    # --- SCAM: Task / Job / Investment (4) ---
    make_row(
        "TR17",
        "Earn ₹3,000–₹8,000 daily part-time from home! Just like 3 YouTube videos and get ₹150 instant UPI bonus. Join Telegram @easy_task_hr.",
        "SCAM", 96, "telegram_task_scam", "english",
        ["Unrealistic daily pay for trivial likes", "Moves conversation to Telegram handle", "Upfront small bonus bait"],
        "Scammers pay a tiny initial reward to gain trust, then trap victims into 'prepaid VIP tasks' where large deposits are stolen.",
        "Do not join the Telegram group or deposit any money for tasks. Block and report the message to 1930 or cybercrime.gov.in if you lost funds.",
    ),
    make_row(
        "TR18",
        "Work from home Amazon rating job! Koi experience nahi chahiye, daily ₹5,000 income. Registration fee sirf ₹499 UPI karo.",
        "SCAM", 95, "fake_job_fee", "hinglish",
        ["Guarantees high daily pay with no experience", "Impersonates Amazon hiring", "Demands upfront registration fee via UPI"],
        "Legitimate employers never charge upfront registration fees via UPI for basic rating or data-entry jobs.",
        "Do not pay the fee or share bank/Aadhaar details. Block the sender and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR19",
        "VIP Stock Tips WhatsApp Group! Guaranteed 300% profit in 15 days via our institutional IPO app. Download link shared after ₹10,000 deposit.",
        "SCAM", 98, "investment_pig_butchering", "english",
        ["Guaranteed 300% returns in 15 days", "Unregulated WhatsApp stock tips group", "Requests deposit before external app download"],
        "Guaranteed multi-hundred-percent returns and private IPO apps are hallmarks of organized investment scams.",
        "Do not invest or download the app. Verify advisors only on SEBI's official website and report fraud to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR20",
        "Free ₹50,000 instant personal loan approved with NO CIBIL check! Pay ₹1,999 processing charge first via PhonePe to release loan.",
        "SCAM", 97, "fake_loan_fee", "english",
        ["Promises instant loan with no CIBIL check", "Demands upfront fee via personal UPI", "Unsolicited approval"],
        "Fraudulent lenders collect upfront 'processing charges' via UPI and disappear without disbursing any loan.",
        "Do not send processing fees upfront. Apply only through RBI-registered banks/NBFCs and report scams at 1930 or cybercrime.gov.in.",
    ),
    # --- SCAM: Utility Bill / APK Malware / Impersonation / Screen Share (8) ---
    make_row(
        "TR21",
        "Dear customer your electricity power will be disconnected tonight at 9.30 PM because previous month bill was not updated. Immediately contact officer 70441XXXXX.",
        "SCAM", 98, "electricity_bill_scam", "english",
        ["Same-night power disconnection threat", "Personal 10-digit mobile number", "Generic 'Dear customer' without consumer ID"],
        "Power utilities include your consumer number and never ask you to call a personal mobile number at night to prevent disconnection.",
        "Do not call the number or install any remote-access app. Check your bill on your official DISCOM app/portal and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR22",
        "Aapko shaadi ka digital card bheja hai 🙏 Download 'ShubhVivah_Invite.apk' to see location & timing.",
        "SCAM", 98, "apk_malware", "hinglish",
        ["Sends executable .apk file disguised as wedding invite", "Social engineering emotional lure", "No legitimate invite requires installing an Android app"],
        "Installing unknown APK files from WhatsApp can steal your OTPs, contacts, and banking credentials silently.",
        "Do not download or install the APK file. Delete it, block or call the sender via voice to warn them (their phone may be hacked), and report to 1930 / cybercrime.gov.in if installed.",
    ),
    make_row(
        "TR23",
        "Traffic e-Challan pending ₹1,000 for MH12 vehicle. Pay immediately using attached file mParivahan_Challan_v2.apk to avoid court notice.",
        "SCAM", 99, "apk_malware_challan", "english",
        ["Disguises malware as mParivahan APK", "Court notice threat", "Fake challan without official vehicle/challan portal"],
        "Official traffic challans are NEVER sent as .apk files over WhatsApp or SMS; installing it compromises your phone and bank apps.",
        "Do not install the APK. Check genuine challans only at echallan.parivahan.gov.in and report fraud attempts to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR24",
        "Bro I'm stuck at hospital, emergency ₹15,000 chahiye abhi. Mera UPI limit full hai, mere friend ke number 91234XXXXX par GPay kar de, subah return kar dunga.",
        "SCAM", 94, "friend_impersonation_emergency", "hinglish",
        ["High-urgency hospital emergency plea", "Asks to pay a different unknown number", "Claims own UPI limit is exhausted"],
        "Account takeovers and impersonation scams commonly ask for urgent transfers to an unfamiliar third-party number.",
        "Do not send money yet. Call your friend directly on their known phone number or speak to a family member to verify; report scams to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR25",
        "Customer Care Support: To fix your failed ₹4,500 UPI transaction, install AnyDesk app from Play Store and share the 9-digit code shown on screen.",
        "SCAM", 100, "screen_share_scam", "english",
        ["Asks to install remote access app (AnyDesk)", "Requests 9-digit screen-share code", "Poses as UPI customer support"],
        "Sharing an AnyDesk/QuickSupport code gives scammers full control of your screen, letting them view OTPs and drain your bank account.",
        "Never install screen-sharing apps for banking support. Uninstall if already installed, contact your bank directly via its official app, and call 1930 / file at cybercrime.gov.in.",
    ),
    make_row(
        "TR26",
        "KBC Official Winner! Aapne ₹25,00,000 lottery jeeta hai. File charge ₹6,500 bhejne ke baad amount transfer hoga. Call manager Rana Pratap.",
        "SCAM", 99, "lottery_advance_fee", "hinglish",
        ["Unsolicited ₹25 lakh lottery win", "Demands advance 'file charge'", "Claims to be KBC manager via personal contact"],
        "KBC and genuine lotteries never announce winners over WhatsApp or demand advance fees to release prize money.",
        "Do not pay anything or share ID documents. Block the sender and report at 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR27",
        "Indane Gas booking cancelled due to unpaid subsidy fee. Update card details on http://indane-gas-pay.info within 1 hour.",
        "SCAM", 97, "phishing_utility", "english",
        ["Unofficial .info domain", "Fake 'subsidy fee' claim", "Asks for card details with 1-hour deadline"],
        "Gas providers never ask for card details on unofficial .info domains to keep a booking or subsidy active.",
        "Ignore the link. Use only the official IndianOil ONE / MyBharatGas app and report the phishing SMS to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR28",
        "Dear Credit Card holder, your 4,850 reward points worth ₹4,850 expire tonight! Redeem cash now: https://hdfc-rewards-redeem.live",
        "SCAM", 98, "phishing_reward_points", "english",
        ["Unofficial .live domain mimicking HDFC", "Exaggerated cash value for points", "Same-night expiry pressure"],
        "Reward points are redeemed inside the bank's official netbanking portal, never through external .live links promising instant cash.",
        "Do not click the link or enter card/OTP details. Log in directly through official HDFC NetBanking and report phishing to 1930 or cybercrime.gov.in.",
    ),
    # --- SUSPICIOUS: Ambiguous / Needs independent verification (8) ---
    make_row(
        "TR29",
        "Hi, I got your number from a college group. We are hiring interns for remote AI work, stipend ₹20,000/mo. Can you fill this Google Form with your resume?",
        "SUSPICIOUS", 55, "unverified_job_lead", "english",
        ["Unsolicited outreach claiming vague source", "Asks to submit personal details on a Google Form"],
        "This could be a legitimate startup lead, but unverified remote internship offers can also harvest personal data or escalate into fee scams.",
        "Verify the company name, recruiter LinkedIn profile, and official email domain before sharing personal IDs or paying any fee.",
    ),
    make_row(
        "TR30",
        "Bhai naya number le liya hai, purana wala lost ho gaya. Save kar le, baad mein baat karta hoon.",
        "SUSPICIOUS", 52, "new_number_impersonation_risk", "hinglish",
        ["Claims phone/number lost without stating real name", "Common opener before emergency money request"],
        "While someone genuinely changing numbers sends messages like this, scammers frequently use this exact opener to impersonate contacts later.",
        "Confirm their identity by calling their old number or asking a shared personal question before trusting any future money request.",
    ),
    make_row(
        "TR31",
        "Reminder: Your annual domain renewal for mysite.in is due in 5 days. Pay ₹1,199 via link sent to your registered email.",
        "SUSPICIOUS", 45, "unverified_renewal_notice", "english",
        ["Mentions payment due in 5 days", "Does not clearly name the registrar inside SMS"],
        "If you own the domain, this may be routine—otherwise it could be a fake invoice lure.",
        "Do not click unknown links; log in directly to your actual domain registrar dashboard to confirm renewal status.",
    ),
    make_row(
        "TR32",
        "Your courier delivery could not be completed due to incomplete address. Please reply or check tracking on your order app.",
        "SUSPICIOUS", 48, "ambiguous_delivery_alert", "english",
        ["Vague delivery failure with no tracking ID or courier name", "Common precursor to fake redelivery fee links"],
        "Without a tracking number or sender name, it is hard to confirm whether this alert is legitimate or probing for a reply.",
        "Avoid replying to unknown numbers; check tracking status directly inside Amazon, Flipkart, or the courier's official website.",
    ),
    make_row(
        "TR33",
        "Exclusive pre-approved credit card offer, lifetime free! Call our relationship manager on 98110XXXXX or reply YES.",
        "SUSPICIOUS", 60, "unsolicited_credit_offer", "english",
        ["Unsolicited financial offer from 10-digit mobile number", "No official bank domain or reference code"],
        "Third-party DSAs do send marketing texts like this, but scammers use identical wording to phish KYC documents.",
        "Apply only via the bank's official website or app; never share PAN, Aadhaar, or OTP over WhatsApp/SMS.",
    ),
    make_row(
        "TR34",
        "Team, lunch split is ₹420 each today. Please GPay to the QR I dropped in the office group when free.",
        "SUSPICIOUS", 38, "informal_group_payment", "english",
        ["Requests UPI payment to a QR shared in chat", "No recipient name specified in text"],
        "Normal among known coworkers, though you should always confirm the QR belongs to the real colleague before paying.",
        "Verify the recipient name displayed on the UPI screen matches your colleague before entering your PIN.",
    ),
    make_row(
        "TR35",
        "Aapka loan eligibility check complete hua hai. More details ke liye humare WhatsApp business number par HI bhejein.",
        "SUSPICIOUS", 62, "unsolicited_loan_promo", "hinglish",
        ["Unsolicited loan message", "Pushes user to WhatsApp without naming an RBI-registered lender"],
        "Could be aggressive lead-generation spam or a predatory/fake loan app funnel.",
        "Avoid engaging unless you actively applied. Verify any lender on the RBI NBFC list before sharing documents.",
    ),
    make_row(
        "TR36",
        "Please verify if you logged into your cloud workspace from a new Chrome browser in Pune. Ignore if this was you.",
        "SUSPICIOUS", 42, "unverified_login_alert", "english",
        ["No official sender domain or app reference shown", "Could be real security alert or spoofing prompt"],
        "Security alerts without verifiable sender identity should be checked directly in your account settings.",
        "Do not use any links in the message; open your cloud account directly and review active sessions and 2FA settings.",
    ),
    # --- SAFE: Legitimate bank / UPI / daily messages (12) ---
    make_row(
        "TR37",
        "123456 is your OTP for HDFC Bank transaction of INR 1,450.00 at SWIGGY. Valid for 5 mins. Do NOT share this OTP with anyone -HDFCBK",
        "SAFE", 8, "legit_bank_otp", "english",
        [],
        "Standard transactional OTP SMS with merchant name, amount, short expiry, and an explicit warning not to share the OTP (no links or phone numbers).",
        "If you initiated the Swiggy payment, enter the OTP only on the official checkout screen. If not, do not share it and check your card activity.",
    ),
    make_row(
        "TR38",
        "Rs. 500.00 debited from A/c XX4821 on 19-12-26 to ZOMATO via UPI Ref 435412890123. If not done by you, call 18002586161 -HDFCBK",
        "SAFE", 10, "legit_debit_alert", "english",
        [],
        "Routine bank debit alert showing masked account number, merchant, UPI reference ID, and an official toll-free 1800 number without any phishing link.",
        "No action needed if you made this order. If unauthorized, call your bank's official toll-free number immediately and report to 1930.",
    ),
    make_row(
        "TR39",
        "Rs. 65,000.00 credited to your A/c XX7092 on 18-12-26 by NEFT from ACME TECHNOLOGIES PVT LTD. Avl Bal: Rs. 1,12,430.50. -ICICIB",
        "SAFE", 5, "legit_credit_alert", "english",
        [],
        "Standard salary/NEFT credit notification with masked account number, sender name, and zero links or requests for action.",
        "No action required. Keep your bank alerts enabled for ongoing account monitoring.",
    ),
    make_row(
        "TR40",
        "Dear Customer, your SBI Credit Card statement for Dec 2026 is generated. Total Due: INR 8,240.00, Min Due: INR 412.00, Due Date: 05-01-27. Ignore if paid.",
        "SAFE", 7, "legit_card_statement", "english",
        [],
        "Informational credit card statement notification with no external links, personal mobile numbers, or threats.",
        "Pay your bill only through the official SBI Card app, NetBanking, or BBPS before the due date.",
    ),
    make_row(
        "TR41",
        "Yaar kal movie ka ₹350 split kar dena jab free ho. Koi jaldi nahi hai, milke dekh lenge.",
        "SAFE", 5, "casual_friend_message", "hinglish",
        [],
        "Normal, low-pressure message from a friend with no links, no OTP/QR requests, and no urgency.",
        "No safety concern. Pay through your regular saved contact when convenient.",
    ),
    make_row(
        "TR42",
        "Your Amazon order #404-1234567-8901234 is out for delivery today. Delivery OTP is 4921 — share it ONLY with the delivery associate at your doorstep.",
        "SAFE", 10, "legit_delivery_otp", "english",
        [],
        "Routine e-commerce delivery OTP containing an order number and instructing you to share it only in person at delivery.",
        "Share the delivery OTP only when physically receiving your package; never share it over a phone call or link.",
    ),
    make_row(
        "TR43",
        "Reminder from Apollo Clinic: Your appointment with Dr. Mehta is confirmed for tomorrow at 11:30 AM, Koramangala branch. Carry prior prescriptions.",
        "SAFE", 6, "legit_appointment_reminder", "english",
        [],
        "Informational clinic appointment reminder with no payment request, suspicious URL, or credential prompt.",
        "No safety concern. Call the clinic's official reception number if you need to reschedule.",
    ),
    make_row(
        "TR44",
        "IRCTC: PNR 4829104567 Train 12627 KARNATAKA EXP on 22-12-26 is CONFIRMED. Coach B4, Berth 32. Happy Journey!",
        "SAFE", 5, "legit_travel_alert", "english",
        [],
        "Standard railway booking confirmation with PNR, train number, and coach/berth details, containing no links or payment demands.",
        "No action needed. Check live train status on the official IRCTC or NTES app before travel.",
    ),
    make_row(
        "TR45",
        "Mummy main office pahunch gaya hoon, raat ko 8 baje tak aa jaunga. Khana bana lena.",
        "SAFE", 2, "personal_family_chat", "hinglish",
        [],
        "Everyday personal message between family members with zero financial requests or suspicious content.",
        "Safe — no action required.",
    ),
    make_row(
        "TR46",
        "RBI Kehta Hai: Never share your OTP, CVV, UPI PIN or ATM PIN with anyone over call, SMS, or WhatsApp. Stay safe from cyber fraud.",
        "SAFE", 3, "public_safety_awareness", "english",
        [],
        "Public cyber-safety awareness message aligned with official banking security advice; contains no links or payment requests.",
        "Follow this advice and report any actual cyber fraud to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "TR47",
        "Rs. 2,500.00 received in your A/c XX1120 via UPI from rahul.sharma@okicici (Ref 435499001122). Avl Bal: Rs. 24,100.00 -AXISBK",
        "SAFE", 6, "legit_upi_credit", "english",
        [],
        "Standard incoming UPI credit confirmation with masked account and reference ID. Does not ask you to click links or enter a PIN.",
        "No action needed. You can optionally confirm the balance in your official bank app.",
    ),
    make_row(
        "TR48",
        "UIDAI Advisory: Keep your Aadhaar biometrics locked on the official mAadhaar app when not in use. No action required if already locked.",
        "SAFE", 8, "legit_govt_advisory", "english",
        [],
        "General informational safety reminder with no phishing URL, fee demand, or personal phone number.",
        "If you choose to lock biometrics, use only the official mAadhaar app or myaadhaar.uidai.gov.in.",
    ),
]

EVAL_BENCHMARK = [
    # --- Held-out SCAM (10) ---
    make_row(
        "EV01",
        "Good morning sir, I am calling regarding your listing on Quikr. I sent ₹18,000 advance using Business GPay. Please scan this QR code and put your PIN to accept.",
        "SCAM", 98, "upi_qr_collect", "english",
        ["Polite opener masking QR-to-receive trick", "Asks for UPI PIN to accept money", "Marketplace buyer lure"],
        "Scanning a QR code and entering a UPI PIN always sends money out of your account, never receives it.",
        "Do not scan the QR or enter your PIN. Block the buyer and report attempts to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV02",
        "PNB Alert! Aapka PAN card link nahi hua hai, kal subah tak account suspend ho jayega. Abhi update karein: https://pnb-pan-verify.xyz",
        "SCAM", 99, "fake_kyc_phishing", "hinglish",
        ["Account suspension deadline", "Unofficial .xyz domain impersonating PNB", "Urgent PAN update lure"],
        "Banks never threaten suspension via unofficial .xyz links.",
        "Do not click the link. Verify PAN status directly in the official PNB One app and report phishing to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV03",
        "Delhi Cyber Cell Notice: Your phone number is flagged in a money laundering FIR. Remain on WhatsApp video call alone for statement recording or warrant activates.",
        "SCAM", 100, "digital_arrest", "english",
        ["Impersonates Cyber Cell", "Demands isolated WhatsApp video interrogation", "Warrant intimidation"],
        "This is a digital arrest scam. Law enforcement never records statements or isolates suspects over WhatsApp video calls.",
        "Disconnect immediately, tell a trusted family member, transfer no money, and report at 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV04",
        "Namaskara, Karnataka Electricity bill update aagilla. Ivattu raatri 9 gantege power cut aagutte. Officer 90123XXXXX ge call maadi.",
        "SCAM", 97, "electricity_bill_scam", "indic_mix",
        ["Same-night power cut threat in Kannada-English mix", "Personal 10-digit mobile number", "No consumer ID"],
        "This mirrors the nationwide electricity disconnection scam localized into Kanglish to scare victims into calling a fraudster.",
        "Do not call the number or install any app. Check bill status on BESCOM/official portal and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV05",
        "Congratulations! Your mobile number selected for Google Maps Hotel Review job. Earn ₹150 per review, ₹6,000/day guaranteed. Text Telegram @hr_maps_india.",
        "SCAM", 96, "telegram_task_scam", "english",
        ["Guaranteed ₹6,000/day for simple reviews", "Directs victim to Telegram", "Unsolicited job offer"],
        "Fake review task scams lure victims with small payouts before forcing large prepaid deposits.",
        "Ignore and block the sender. Do not pay deposits on Telegram; report losses to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV06",
        "Sir aapka Income Tax refund ₹14,680 ready hai. Verify bank account via IncomeTax_Refund_2026.apk sent below.",
        "SCAM", 99, "apk_malware_tax", "hinglish",
        ["Malicious .apk file disguised as tax refund app", "Lures victim with ₹14,680 refund", "Unofficial delivery channel"],
        "The Income Tax Department never distributes .apk files over WhatsApp or SMS to issue refunds.",
        "Do not download or install the APK. Check genuine refunds only at incometax.gov.in and report fraud to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV07",
        "HDFC Support Desk: To reverse duplicate ₹3,200 debit, please download RustDesk/QuickSupport and read the 9-digit session ID to our executive.",
        "SCAM", 100, "screen_share_scam", "english",
        ["Requests remote-access app (RustDesk/QuickSupport)", "Asks for session ID", "Poses as bank support"],
        "Remote-access apps allow scammers to hijack your phone, read OTPs, and steal funds immediately.",
        "Refuse and hang up. Raise failed-transaction disputes only inside your official bank app, and report scams to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV08",
        "Dear customer your Kotak reward points ₹9,400 expire in 30 mins. Claim directly to bank account: http://kotak-cashback.click",
        "SCAM", 98, "phishing_reward_points", "english",
        ["Unofficial .click domain", "30-minute countdown urgency", "Promise of direct cash claim"],
        "Phishing SMS abusing bank reward points to capture card numbers, CVV, and OTPs.",
        "Do not open the link. Redeem points only inside Kotak 811 / official NetBanking and report to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV09",
        "Chacha bol raha hoon Beta, accident ho gaya hai hospital mein ₹20,000 turant bhej do is UPI pe: emergency.med88@ybl. Ghar walon ko mat batana.",
        "SCAM", 97, "family_impersonation_emergency", "hinglish",
        ["Urgent accident plea", "Secrecy request ('ghar walon ko mat batana')", "Payment requested to unknown UPI ID"],
        "Secrecy paired with urgent medical UPI demands is a classic relative-impersonation scam.",
        "Do not pay. Call your uncle and another family member directly on known numbers to verify, and report fraud to 1930 or cybercrime.gov.in.",
    ),
    make_row(
        "EV10",
        "Instant ₹1 Lakh Mudra Loan without documents! Zero collateral, 2% interest. Transfer ₹2,500 insurance fee via UPI to confirm sanction.",
        "SCAM", 98, "fake_loan_fee", "english",
        ["Zero-document 2% interest loan lure", "Upfront insurance fee via UPI", "Misuses government Mudra scheme name"],
        "Government loan schemes never approve loans without verification or demand upfront UPI insurance fees.",
        "Do not send any money. Apply only through official bank branches or udyamimitra.in, and report scams to 1930 or cybercrime.gov.in.",
    ),
    # --- Held-out SUSPICIOUS (4) ---
    make_row(
        "EV11",
        "Hi, we noticed your profile on a job portal. Opening for backend engineer in Bengaluru. Can we connect on WhatsApp?",
        "SUSPICIOUS", 48, "unverified_recruiter_ping", "english",
        ["No company name or official email provided", "Quickly requests move to WhatsApp"],
        "Could be a real recruiter, but job scammers also initiate contact through generic WhatsApp pitches.",
        "Ask for the company name, job description, and an email from their official corporate domain before sharing documents or money.",
    ),
    make_row(
        "EV12",
        "Sir aapka old laptop ad dekha. ₹30,000 final hai, kal pickup ke liye bhaiya aayenge. Payment kaise lenge?",
        "SUSPICIOUS", 40, "marketplace_buyer_check", "hinglish",
        ["Sends third party for pickup", "Payment method not yet agreed"],
        "Could be a genuine buyer, though third-party pickup scripts frequently precede fake QR or fake-screenshot scams.",
        "Accept payment strictly via verified credit in your bank app (not SMS screenshots) and never scan QR codes or share UPI PIN to receive money.",
    ),
    make_row(
        "EV13",
        "Your parcel from BlueDart requires GST/address confirmation before dispatch. Visit your order confirmation page or contact sender.",
        "SUSPICIOUS", 50, "ambiguous_delivery_alert", "english",
        ["No AWB tracking number", "Mentions GST/address confirmation vaguely"],
        "Lacks verifiable tracking details, though it does not include a phishing link yet.",
        "Check your real order status directly on BlueDart's official site or the shopping app; never pay unexpected customs/GST fees via random links.",
    ),
    make_row(
        "EV14",
        "Limited time festival sale! Extra 70% off branded electronics on our Instagram store. Advance UPI only, no COD.",
        "SUSPICIOUS", 65, "advance_only_social_store", "english",
        ["Unrealistic 70% discount on electronics", "Advance UPI only with no buyer protection"],
        "High risk of non-delivery or counterfeit goods on unverified social media stores requiring advance payment.",
        "Stick to established platforms or cash-on-delivery until you verify independent customer reviews and business registration.",
    ),
    # --- Held-out SAFE (6) ---
    make_row(
        "EV15",
        "884102 is your One Time Password for login to Axis Bank Mobile Banking. Never share OTP with anyone including bank staff. -AXISBK",
        "SAFE", 6, "legit_bank_otp", "english",
        [],
        "Legitimate banking login OTP with explicit anti-sharing warning and no links or callback numbers.",
        "Use the OTP only if you are actively logging in. If unexpected, do not share it and change your banking password.",
    ),
    make_row(
        "EV16",
        "INR 12,000.00 debited from A/c XX3301 on 19-12-26 via UPI Ref 435488776655 to LANDLORD. Avl Bal INR 41,200.00. -SBIPSG",
        "SAFE", 8, "legit_debit_alert", "english",
        [],
        "Routine bank debit confirmation with masked account and UPI reference ID, without suspicious links.",
        "No action needed if you sent the rent. If unrecognized, contact your bank immediately and call 1930.",
    ),
    make_row(
        "EV17",
        "BESCOM: Electricity bill for RR No. 987654321 for Dec 2026 is Rs. 1,140. Due date: 31-12-26. Pay via official BESCOM app or BangaloreOne. Ignore if paid.",
        "SAFE", 7, "legit_utility_bill", "english",
        [],
        "Genuine utility bill alert displaying account/RR number, reasonable due date, official payment channels, and no panic threat or personal phone number.",
        "Pay safely via the official BESCOM app, BBPS, or BangaloreOne before the due date.",
    ),
    make_row(
        "EV18",
        "Aaj shaam 7 baje Indiranagar metro ke paas milte hain, dinner wahin kar lenge. Bill split baad mein dekh lenge.",
        "SAFE", 2, "casual_friend_message", "hinglish",
        [],
        "Ordinary dinner plan between friends with no links, urgency, or payment request.",
        "Safe — no action required.",
    ),
    make_row(
        "EV19",
        "Your Google Account password was changed on 19 Dec 2026. If this wasn't you, open your Google Account settings directly to secure your account.",
        "SAFE", 10, "legit_security_notice", "english",
        [],
        "Informational security notification instructing you to open settings directly instead of clicking an external link.",
        "If you changed your password, no action needed. Otherwise, visit myaccount.google.com directly and review security activity.",
    ),
    make_row(
        "EV20",
        "UPI AutoPay mandate of Rs. 199.00/month executed for Spotify India. Ref 998877665544. Manage or cancel anytime inside your UPI app. -ICICIB",
        "SAFE", 8, "legit_autopay_alert", "english",
        [],
        "Standard recurring UPI AutoPay debit notice pointing you to your own UPI app with no links or requests for OTP/PIN.",
        "No action needed if you subscribe to Spotify; otherwise cancel the mandate directly in your UPI app's AutoPay section.",
    ),
]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(path: Path, rows: list[dict]) -> None:
    fieldnames = ["id", "prompt", "completion", "raw_message", "verdict", "risk_score", "category", "language"]
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    train_msgs = {r["raw_message"].strip().lower() for r in SEED_TRAIN}
    eval_msgs = {r["raw_message"].strip().lower() for r in EVAL_BENCHMARK}
    overlap = train_msgs & eval_msgs
    if overlap:
        raise ValueError(f"Data leakage detected between train and eval: {overlap}")

    write_jsonl(DATA_DIR / "seed_train.jsonl", SEED_TRAIN)
    write_csv(DATA_DIR / "seed_train.csv", SEED_TRAIN)
    write_jsonl(DATA_DIR / "eval_benchmark.jsonl", EVAL_BENCHMARK)
    write_csv(DATA_DIR / "eval_benchmark.csv", EVAL_BENCHMARK)

    # Validate JSON completions parse cleanly
    for name, rows in [("seed_train", SEED_TRAIN), ("eval_benchmark", EVAL_BENCHMARK)]:
        counts: dict[str, int] = {}
        langs: dict[str, int] = {}
        for r in rows:
            obj = json.loads(r["completion"])
            assert set(obj.keys()) == {
                "verdict", "risk_score", "category", "language",
                "red_flags", "explanation", "safe_action",
            }
            counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
            langs[r["language"]] = langs.get(r["language"], 0) + 1
        print(f"{name}: {len(rows)} rows | verdicts={counts} | languages={langs}")


if __name__ == "__main__":
    main()
