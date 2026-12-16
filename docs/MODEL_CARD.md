# Model card — PayRakshak AI

## Intended use

An educational simulation of a pre-payment check. The system predicts what a short fictional narrative describes and compares that with explicit transaction fields. It does not identify fraudsters, verify a recipient, or evaluate a real transaction.

## Data and model

- **Training:** 152 hand-labelled, synthetic examples across two tasks: 96 intent examples and 56 context examples. Includes English, Devanagari Hindi, and Roman-script Hindi/Hinglish. Examples are in [intent_model.py](../intent_model.py); no customer, bank, or Paytm data is used.
- **Features:** word unigrams/bigrams and character 2–5 grams with sublinear TF-IDF, feeding two logistic-regression classifiers. Using character n-grams allows partial overlap with unfamiliar spellings, but does not establish robust multilingual performance.
- **Policy:** intent below 0.52 is marked unclear; context below 0.62 is marked unknown. A recognized send/receive mismatch or pressure flag produces **Stop & verify**. Missing/uncertain context, unclear intent, and mismatched explicitly supplied recipient names can produce **Review required**. **No mismatch found** is not a clearance or guarantee. The class probabilities are not calibrated for fraud prediction.
- **Deployment:** Python trains with a pinned scikit-learn version. The export contains vocabulary, IDF values and fitted coefficients, not a serialized executable Python object. The Worker reproduces feature extraction and scoring without retraining or contacting an AI provider.

## Evaluation

Run `python evaluate.py` on the versioned [synthetic challenge set](../data/scenario_challenge.json). Expected labels reflect the intended action for fictional scenarios; they are not real fraud outcomes.

| Expected action | Predicted stop | Predicted review | Predicted no mismatch |
|---|---:|---:|---:|
| Stop & verify | 8 | 0 | 0 |
| Review required | 0 | 6 | 0 |
| No mismatch found | 0 | 1 | 9 |

**Observed: 23/24 exact policy-label matches.** The routine Hindi case “मैं दुकान का बिल भरना चाहता हूँ।” was routed to review because intent confidence was below the acceptance threshold. This is a usable fail-closed behavior in the simulator, but unnecessary friction for a real user.

The cases are small, synthetic, hand-authored for this project, and not independently labelled; wording can resemble training examples. The numbers are not an estimate of production accuracy or harm reduction. The 162 export parity cases include training utterances and are regression tests for numerical/behavioral agreement, not independent validation.

## Failure modes and next steps

- Negation, coded or unfamiliar language, mixed intentions, and subtle pressure can be misread. The model cannot infer what happened outside the description.
- Testing with unfamiliar wording, dialects and code-switching is limited. Start with an independent, consented and anonymized benchmark before considering calibration or threshold tuning.
- The recipient check compares supplied strings; it does not verify aliases, transliteration, or ownership of any payment account.
- A future study should report missed warnings, false stops, review burden, and results by language. Do not use this prototype to make payment decisions.
