# PayRakshak AI — IntentIQ

**Authenticate the intention, not just the transaction.** Prototype for Paytm Build for India AI Hackathon, Cross-Cutting Plays / Trust as a product feature.

## Run locally

Python 3.10+ recommended. In the project folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000 in a browser. No paid API, API key or bank account required.

## Demo
1. Refund mismatch: stated intent to receive versus simulated debit.
2. Suspicious pressure: intent agrees with transaction, yet surrounding context warrants a warning.
3. Wrong recipient: explicit comparison of fictional names.
4. Routine payment and Hindi scenario. Try an original scenario with the custom option.

## What is real
The local backend trains two actual machine-learning classifiers (word/character TF-IDF + logistic regression) on hand-labelled synthetic examples when starting. It classifies free-text payment intent and contextual manipulation indicators. A deterministic policy checks discrepancies and generates conservative instructions. The fictional transaction is supplied by the demo UI. Browser speech synthesis can read English guidance if available. Results are not hard-coded per scenario.

## Limitations and safeguards
- Synthetic data only; not a calibrated production fraud probability or a reliable financial security product. Never rely on this prototype for real transactions.
- Limited language and contextual coverage, no image/voice capture or LLM, no actual Paytm integration, no transaction execution or approval, no guaranteed prevention. Voice output depends on browser support.
- Confidence is model classification confidence, not real-world fraud likelihood. The model can be wrong. No mismatch found never means safe.
- No PIN, OTP, private messages, account connections or payment data should be entered. Local server binds to localhost and performs no network calls, persistence, or external analytics.
- Future production route: consent, data minimization, reviewed multilingual model, independently labelled evaluation data, Paytm security review and applicable RBI/NPCI partner and privacy requirements.
- Future scope: screenshot understanding and opt-in trusted-person assistance. These are not implemented.
- This prototype is not an official Paytm application and is not endorsed by Paytm.

## Test
```bash
python test_model.py
```

Held-out synthetic checks are illustrative only, not unbiased real-world accuracy results.

Team: IntentIQ — Md Aamir Badar.

The reproducible CLI demonstration is `python demo_cli.py`. It generates new model predictions on six fictional examples, including a free-text example, as JSON. The supplied walkthrough video visualises these actual model outputs, not a screen recording of the browser. The HTTP backend was tested; browser UI execution requires verification on your local machine.
