# Model card — PayRakshak AI

## Intended use

An educational simulation of a pre-payment check. The system predicts what a short fictional narrative describes and compares that with explicit transaction fields. It does not identify fraudsters, verify a recipient, or evaluate a real transaction.

## Data and model

- **Training:** 256 hand-labelled, synthetic examples across two tasks: 164 intent examples and 92 context examples, of which 62 and 32 are Devanagari. Includes English, Devanagari Hindi, and Roman-script Hindi/Hinglish. Examples are in [data/training.json](../data/training.json), kept there rather than inline so changes to the training set are reviewable in a diff; no customer, bank, or Paytm data is used.
- **Features:** word unigrams/bigrams and character 2–5 grams with sublinear TF-IDF, feeding two logistic-regression classifiers. Using character n-grams allows partial overlap with unfamiliar spellings, but does not establish robust multilingual performance.
- **Policy:** intent below 0.52 is marked unclear; context below 0.62 is marked unknown. Note that this means low confidence *lowers* the verdict: a contradicted direction described too vaguely to clear 0.52 yields Review required rather than Stop & verify. See failure modes. A recognized send/receive mismatch or pressure flag produces **Stop & verify**. Missing/uncertain context, unclear intent, and mismatched explicitly supplied recipient names can produce **Review required**. **No mismatch found** is not a clearance or guarantee. The class probabilities are not calibrated for fraud prediction.
- **Deployment:** Python trains with a pinned scikit-learn version. The export contains vocabulary, IDF values and fitted coefficients, not a serialized executable Python object. The Worker reproduces feature extraction and scoring without retraining or contacting an AI provider.

## Evaluation

Run `python eval_report.py`. It scores three versioned sets, audits each for verbatim overlap with the training data, and reports Wilson intervals and repeated-CV model accuracy.

| Set | n | Verbatim overlap | Policy agreement | 95% CI |
|---|---:|---:|---:|---|
| [challenge](../data/scenario_challenge.json) | 24 | 46% | 100% | [86%, 100%] |
| [holdout](../data/scenario_holdout.json) | 26 | 0% | 69.2% | [50%, 83%] |
| [hindi probe](../data/scenario_hindi_probe.json) | 26 | 0% | 80.8% | [62%, 91%] |

The challenge set reuses training wording in 11 of 24 cases and is retained as a regression test, not as evidence of generalisation. The two held-out sets were authored before the training data was last expanded and are never copied into it.

Cross-validated accuracy (repeated 5-fold, 10 repeats): **intent 0.804**, 95% of folds in [0.65, 0.88], against a 0.33 majority baseline; **context 0.905**, folds in [0.79, 1.00], against 0.50. Training accuracy is 1.000 on both tasks, so only the cross-validated figures are meaningful and the class probabilities are not calibrated.

A caveat on method: the Hindi probe set was used to diagnose a direction failure, and training data was then added for that *pattern* (merchant or employer in the payer role) though never for its sentences. Its 80.8% is therefore not a fully blind measurement any more. A fresh Hindi set should be authored before the next round of data work.

## Failure modes and next steps

- **Uncertainty lowers the verdict.** The same refund/send contradiction scores Stop & verify at 0.91 confidence and only Review required when described vaguely enough to fall under 0.52 — and the vague description is the one a pressured user writes. Escalating instead was measured: it recovers missed stops but converts routine payments into false stops, because escalation amplifies the errors of a classifier that is 0.80 accurate cross-validated. Unresolved; it is a trade, and n=26 cannot settle it.
- **Negation is not representable.** "Nobody is rushing me" contains the vocabulary of pressure and is flagged as pressure. This is a property of bag-of-ngrams features, not a tuning problem.
- **Routine payments are over-flagged.** 5 of 8 ordinary Hindi payments and 3 of 8 ordinary English ones are routed to review or stop. Friction, not danger, but it is the error the model makes most.
- Coded or unfamiliar language, mixed intentions, and subtle pressure can be misread. The model cannot infer what happened outside the description.
- **Changing the estimator will not help.** LinearSVC, SGD, ComplementNB and logistic regression all fall between 0.72 and 0.75 cross-validated intent accuracy on the previous dataset, inside each other's intervals; a grid over C selects the hand-chosen value. The binding constraints are data volume and the ~40 lines of JavaScript the Worker uses to reproduce inference.
- Testing with unfamiliar wording, dialects and code-switching is limited. Start with an independent, consented and anonymized benchmark before considering calibration or threshold tuning.
- The recipient check compares supplied strings; it does not verify aliases, transliteration, or ownership of any payment account.
- A future study should report missed warnings, false stops, review burden, and results by language. Do not use this prototype to make payment decisions.
