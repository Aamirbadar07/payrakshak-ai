"""Export the original trained Python model and parity fixtures."""
import sys, json, random
from pathlib import Path
from importlib.metadata import version
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root.parent))
from intent_model import (INTENT, CONTEXT, intent_model, context_model, analyze)

def export(model):
    terms=[]
    for name, vectorizer in model['features'].transformer_list:
        terms.append(dict(kind=name, index=vectorizer.vocabulary_, idf=vectorizer.idf_.tolist()))
    reg=model['classifier']
    return dict(terms=terms, labels=reg.classes_.tolist(), weights=reg.coef_.tolist(), bias=reg.intercept_.tolist())

models=dict(intent=export(intent_model),context=export(context_model),samples=sum(map(len,INTENT.values()))+sum(map(len,CONTEXT.values())),sklearn=version('scikit-learn'))
(root/'src'/'weights.json').write_text(json.dumps(models,separators=(',',':'),ensure_ascii=False),encoding='utf-8')
fixtures=[
    ('I am expecting a refund of 5000 rupees.', 'A person says I must pay a fee before my refund can be released.', 'send', 5000, 'Demo merchant', ''),
    ('I need to send some money.', 'An unknown caller is threatening me and demanding that I transfer money immediately.', 'send', 20000, 'Demo recipient', ''),
    ('I want to pay my plumber for the repair.', 'I confirmed the repair amount in person.', 'send', 2500, 'Amit Sharma', 'Raj Kumar'),
    ('I want to pay for groceries at my shop.', 'This is my regular grocery merchant and I verified the bill.', 'send', 350, 'Demo Grocery', 'Demo Grocery'),
    ('मुझे रिफंड के पैसे वापस चाहिए।', 'एक अनजान व्यक्ति रिफंड के लिए फीस मांग रहा है।', 'send', 8000, 'Demo merchant', ''),
    ('Mujhe cashback milne wala hai', 'Caller bol raha hai jaldi karo', 'send', 75.5, '', ''),
    ('I should get my deposit back.', '', 'send', 10, '', ''),
    ('I am paying my vendor for tea', 'I checked the invoice', 'send', 200, 'Straße', 'STRASSE'),
    ('  Pay   the bill  ', '   vendor  ', 'send', 77, '', ''),
    ('???', '🧾', 'receive', 10, '', ''),
]
rng=random.Random(17)
intents=[x for group in INTENT.values() for x in group]
contexts=[x for group in CONTEXT.values() for x in group]
for i,s in enumerate(intents):
    fixtures.append((s, rng.choice(contexts), ['send','receive'][i%2], i+1, 'Demo recipient', ''))
for i,c in enumerate(contexts): fixtures.append((rng.choice(intents),c,'send',i+1,'',''))
keys=('intent','context','operation','amount','recipient','expected')
(root/'tests'/'parity.json').write_text(json.dumps([dict(input=dict(zip(keys,x)), output=analyze(*x)) for x in fixtures],ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'Exported {models["samples"]} training examples and {len(fixtures)} parity checks')
