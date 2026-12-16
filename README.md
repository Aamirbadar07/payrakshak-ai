# PayRakshak AI

**Can you tell when a "refund" is actually a debit?** PayRakshak is an interactive simulator for a pre-payment check. You describe what you think a fictional UPI transaction will do; it compares that against what the transaction would actually do and explains the gap.

**[Try the live demo](https://payrakshak-ai.bracedpangolin64.chatgpt.site)** · no sign-in, no API key. Pick **Refund mismatch → Analyse before payment** to see the main flow in under a minute.

A personal portfolio project by **Md Aamir Badar**, developed from the IntentIQ hackathon prototype. Not a Paytm product and not a real-money fraud detector.

## The headline number, honestly

| Evaluation set | Policy agreement | Verbatim training overlap |
|---|---:|---:|
| `scenario_challenge.json` (n=24) | 95.8% | 46% |
| `scenario_holdout.json` (n=26) | 65.4% | 0% |

The challenge set reuses training wording in 11 of 24 cases, so most of that 95.8% measures recall of phrasings the model has already seen. On 26 independently worded cases it scores 65.4%. Cross-validated intent accuracy is **0.74, with 95% of folds falling between 0.58 and 0.89** — on 96 training examples, nothing narrower than that is claimable. `python eval_report.py` prints all of it, including the overlap audit against itself.

Both numbers come from small, hand-authored, synthetic data. Neither is an estimate of real-world fraud detection.

## What the simulator does

| Scenario | Verdict |
|---|---|
| You expect a refund; the transaction sends money | **Stop & verify** — stated intent contradicts the payment direction |
| Someone is applying pressure, direction agrees | **Stop & verify** — context alone can raise the verdict |
| Expected and displayed recipient names differ | **Review required** — verify the recipient independently |
| Fictional grocery payment, details agree | **No mismatch found** — which is not a safety guarantee |

Try the Hindi preset or write a **fictional** scenario of your own. Results are computed from your text, not looked up from the preset.

## How it works

```text
HTML/CSS/JS → POST /api/analyze → validation → intent + context classifiers
  → deterministic policy → explanation
```

- **Model.** Word uni/bigrams and character 2–5 grams with sublinear TF-IDF feed two logistic-regression classifiers: one for direction (send / receive / unclear), one for whether the context reads as pressure.
- **Policy.** Rules — not the model — decide the verdict, from the predicted direction, the pressure reading, and explicitly supplied recipient names. A direction below 0.52 is treated as unclear and a pressure reading below 0.62 as unknown; both currently produce **Review required** rather than **Stop & verify**, which means low confidence lowers the verdict. See [Known limits](#known-limits).
- **Serving.** The Python server is local-only. The public demo runs the exported weights and the same policy in a JavaScript Worker, with no external inference API on either path.
- **One normalisation contract.** `normalize.py` and `normalize.mjs` define the same trim set and NFKC case-fold. Python's `str.strip()` and JavaScript's `trim()` disagree on U+001C–U+001F, U+0085 and U+FEFF, and `casefold()` folds characters `toLowerCase()` does not — enough to make the local server and the hosted demo return different verdicts for the same bytes. The parity suite holds 28 fixtures that fail if either side drifts.

## Run locally

Tested on Python 3.12.

```bash
git clone https://github.com/Aamirbadar07/payrakshak-ai.git
cd payrakshak-ai
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:8000](http://127.0.0.1:8000). `python demo_cli.py` reproduces six examples without a browser.

## Test and reproduce

```bash
python -m unittest -v        # 11 tests: inference, policy, HTTP contract
python eval_report.py        # overlap audit, both sets, CV with intervals

# Node.js 22+ (tested on 24)
python web/scripts/export-model.py
npm --prefix web run build
npm --prefix web test        # 190 Python-to-Worker parity cases
npm --prefix web run dev     # Worker at localhost:5173
```

The 190 parity cases check that the exported model and policy reproduce Python's behaviour, including the adversarial normalisation inputs. They are regression tests for cross-runtime agreement, not accuracy results. Model artifacts are generated from the versioned training data rather than committed.

Browser flows, after generating artifacts:

```bash
python -m pip install -r requirements-browser.txt
python -m playwright install chromium
python qa/browser_smoke.py
```

## Known limits

Read these before drawing conclusions from the demo. Details in the [model card](docs/MODEL_CARD.md).

- **Hindi is the weakest path.** scikit-learn's default token pattern treats Devanagari vowel marks as word boundaries, so `मुझे पैसे वापस चाहिए` yields one usable word token. Devanagari is carried almost entirely by character n-grams, on 18 training examples. The held-out set contains a Hindi refund-direction mismatch the model clears outright.
- **Negation is not represented.** "Nobody is rushing me" contains the vocabulary of pressure and is flagged as pressure.
- **Confidence is not probability.** Training accuracy is 1.000 — 4,700 features separate 96 examples perfectly — so the scores are overconfident and the 0.52 / 0.62 thresholds are hand-set, not calibrated.
- **Uncertainty currently lowers the verdict.** With a clean context, a contradicted direction scored at 0.91 gives **Stop & verify**; the same contradiction described vaguely enough to fall under 0.52 gives only **Review required**. The confused description is the one a pressured user writes. Escalating instead was measured on the held-out set: it recovers two missed stops but converts two routine payments into false stops, because escalation amplifies the errors of a 74%-accurate classifier. It is a real trade, not a fix, and n=26 cannot settle it.
- **Model choice is not the bottleneck.** LinearSVC, SGD, ComplementNB and logistic regression all land between 0.72 and 0.75 cross-validated intent accuracy, inside each other's intervals. More and better-sourced data is the only lever that would move this; a bigger model would also break the zero-dependency Worker demo, which has to re-implement inference in about 40 lines of JavaScript.

## Safe use

Fictional details only. **Never enter a UPI PIN, OTP, account number, or a real private message.** The app does not connect to a bank, verify a transaction, approve a payment, or persist scenario text; the hosted API receives the scenario in order to answer it. Real deployment would need independently sourced and consented data, calibration, a false-stop and missed-warning budget, and far broader language testing. Do not use this to make a payment decision.
