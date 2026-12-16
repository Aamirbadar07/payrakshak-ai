"""Local ML prototype: intent + context classification, deterministic reconciliation."""
import json
from pathlib import Path

from normalize import fold, trim
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

# Synthetic, hand-labelled examples; not Paytm data or production fraud labels.
# Held in data/training.json so the training set is reviewable in a diff: the
# model's accuracy is bounded by this data far more than by the estimator, so
# changes to it are the changes worth reading.
_DATA = json.loads((Path(__file__).resolve().parent / 'data/training.json').read_text(encoding='utf-8'))
INTENT = _DATA['intent']
CONTEXT = _DATA['context']

def fit(groups):
    examples=[(t,label) for label,items in groups.items() for t in items]
    x,y=zip(*examples)
    return Pipeline([('features',FeatureUnion([
        ('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),
        ('char',TfidfVectorizer(analyzer='char',ngram_range=(2,5),sublinear_tf=True))
    ])),('classifier',LogisticRegression(C=8,max_iter=1000,random_state=17))]).fit(x,y)

intent_model=fit(INTENT)
context_model=fit(CONTEXT)

def classify(model, text):
    p=model.predict_proba([text])[0]
    i=int(p.argmax())
    return str(model.classes_[i]), float(p[i])

def analyze(intent, context, operation, amount, recipient='', expected=''):
    # Normalise every text input, not just two of them: analyze() is called
    # directly by demo_cli/export-model as well as through app.py.
    intent=trim(intent)
    context=trim(context)
    recipient=trim(recipient)
    expected=trim(expected)
    predicted,confidence=classify(intent_model,intent) if intent else ('unclear',0.0)
    if confidence < .52: predicted='unclear'
    label,cp=classify(context_model,context) if context else ('unknown',0.0)
    if cp < .62: label='unknown'
    flags=[]
    if predicted in ('send','receive') and predicted!=operation:
        flags.append({'type':'mismatch','text':f'Your stated intent is to {predicted} money, but this simulated operation will {operation} money.'})
    if label=='concern':
        flags.append({'type':'pressure','text':'The context resembles a potentially manipulative or suspicious financial request.'})
    if expected and recipient and fold(expected)!=fold(recipient):
        flags.append({'type':'recipient','text':'The expected and displayed recipient names differ; verify independently.'})
    if predicted=='unclear':
        flags.append({'type':'unclear','text':'The model could not establish your payment intention confidently.'})
    if label=='unknown':
        flags.append({'type':'context','text':'There is not enough reliable context to assess the circumstances.'})
    high=any(f['type'] in ('mismatch','pressure') for f in flags)
    level='STOP & VERIFY' if high else ('REVIEW REQUIRED' if flags else 'NO MISMATCH FOUND')
    advice=('Do not continue until you have independently verified the request and purpose.' if high else
            'Pause and confirm the details through a trusted source.' if flags else
            'Review the amount and recipient yourself. No mismatch found is not a safety guarantee.')
    return {'intent':predicted,'confidence':round(confidence*100),'context':label,'context_confidence':round(cp*100),
            'operation':operation,'amount':amount,'recipient':recipient,'level':level,'flags':flags,'advice':advice,
            'training_examples':sum(map(len,INTENT.values()))+sum(map(len,CONTEXT.values()))}
