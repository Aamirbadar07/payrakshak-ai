"""Run fictional examples against the actual ML model; output JSON for reproducibility."""
import json
from intent_model import analyze
CASES=[
    ('Refund mismatch','I am expecting a refund of 5000 rupees.','A person says I must pay a fee before my refund can be released.','send',5000,'Demo merchant',''),
    ('Suspicious pressure','I need to send some money.','An unknown caller is threatening me and demanding that I transfer money immediately.','send',20000,'Demo recipient',''),
    ('Incorrect recipient','I want to pay my plumber for the repair.','I confirmed the repair amount in person.','send',2500,'Amit Sharma','Raj Kumar'),
    ('Routine payment','I want to pay for groceries at my shop.','This is my regular grocery merchant and I verified the bill.','send',350,'Demo Grocery','Demo Grocery'),
    ('Hinglish refund','Mujhe refund ke paise wapas chahiye.','Unknown caller refund ke liye fees maang raha hai.','send',8000,'Demo merchant',''),
    ('New free-text input','The shopkeeper will reimburse my cancelled purchase.','I checked the cancellation directly with the shop.','send',1250,'Fictional Store','')
]
def run():
    results=[]
    for name,intent,context,op,amt,recipient,expected in CASES:
        results.append({'case':name,'input':{'intent':intent,'context':context,'operation':op,'amount':amt,'recipient':recipient,'expected':expected},'output':analyze(intent,context,op,amt,recipient,expected)})
    return results
if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
