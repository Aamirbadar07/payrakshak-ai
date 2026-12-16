# PayRakshak AI

**Can you spot when a “refund” is really a debit?** PayRakshak is an interactive payment-intent simulator. It reads what a user expects a fictional UPI transaction to do, compares that intent with the proposed action, and explains any mismatch.

**[Try the live demo](https://payrakshak-ai.bracedpangolin64.chatgpt.site)** · No sign-in or API key required. Select **Refund mismatch → Analyse before payment** to see the main flow in under a minute.

This is a personal portfolio project by **Md Aamir Badar**, developed from the IntentIQ hackathon prototype. It is not a Paytm product or a real-money fraud detector.

## What the app demonstrates

| Scenario | What the simulator shows |
|---|---|
| Expecting a refund, but the simulated transaction sends money | **Stop & verify:** stated intent conflicts with the payment direction |
| A payment requested by someone applying pressure | **Stop & verify:** context can trigger a warning even when direction agrees |
| Expected and displayed recipient names differ | **Review required:** independently verify the recipient |
| Fictional grocery payment with matching details | **No mismatch found:** this does not guarantee safety |

Try the Hindi preset or enter a **fictional** custom scenario. The results are generated from your input, not looked up from the preset name.

## How it works

```text
HTML / CSS / JavaScript → POST /api/analyze → input validation
  → intent + context classifiers → deterministic checks → explanation
```

- **Model:** word and character TF-IDF features feed two scikit-learn logistic-regression classifiers. One infers send, receive, or unclear; the other assesses whether the context resembles pressure. Low-confidence predictions can trigger review.
- **Policy:** separate rules check the predicted direction and explicitly supplied recipient names. The amount is validated and displayed; the model does not infer an expected amount or verify identity.
- **Serving:** the Python server is for local use. The public demo runs the exported weights and the same policy logic in a JavaScript Worker. Both serve the same UI without an external inference API.

## Run locally

Tested with Python 3.12. From a clean terminal:

```bash
git clone https://github.com/Aamirbadar07/payrakshak-ai.git
cd payrakshak-ai
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:8000](http://127.0.0.1:8000). Use `python demo_cli.py` to reproduce six examples without a browser.

## Test and reproduce the hosted build

```bash
python -m unittest -v
python evaluate.py

# Requires Node.js 22+ / tested on Node.js 24.
python web/scripts/export-model.py
npm --prefix web run build
npm --prefix web test
npm --prefix web run dev
```

The last command serves the Worker at [localhost:5173](http://127.0.0.1:5173). `web/worker/index.js` is the generated, deployable Worker module. Model artifacts are generated from the versioned synthetic training data instead of committed separately.

- **11 Python tests:** inference, policy rules, and the local HTTP contract.
- **162 Python-to-Worker parity cases:** check that the exported model and policy reproduce Python behavior for these inputs. These are not accuracy results.
- **24 synthetic challenge scenarios:** 23 matched the expected policy label. A normal Hindi payment was flagged for review. This small, hand-authored set is neither independently labelled nor representative of real use. See the [model card and evaluation](docs/MODEL_CARD.md).

Run the [browser smoke tests](qa/browser_smoke.py) after generating the model artifacts:

```bash
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python qa/browser_smoke.py
```

## Limits and safe use

Use fictional details only. **Never enter a UPI PIN, OTP, account number, or private message.** The app does not connect to a bank, verify real transactions, approve payments, or persist scenario text. The hosted API receives the scenario to produce its response. Model confidence is not fraud probability. Real deployment would require independent data and safety evaluation, calibration, and substantially broader language testing.
