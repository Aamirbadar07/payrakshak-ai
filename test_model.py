from intent_model import analyze, classify, intent_model, context_model
intent_test=[
('A cancelled purchase should be reimbursed','receive'),
('The money should be deposited back into my account','receive'),
('I am going to pay the tailor','send'),
('Please transfer my rent to the landlord','send'),
('I am confused about what this request means','unclear'),
('मुझे पैसे वापस मिलेंगे','receive'),
('मैं दुकान का बिल भरना चाहता हूँ','send'),
('mujhe refund wapas milna chahiye','receive'),
('main dost ko paise bhej raha hoon','send'),
('pata nahi ye payment kya hai','unclear'),
]
context_test=[
('Someone on an unsolicited call threatened to close the bank account','concern'),
('They are asking for an urgent transfer to collect the refund','concern'),
('I checked my purchase invoice at the regular store','ordinary'),
('I confirmed the restaurant bill at the counter','ordinary'),
('unknown caller turant fees maang raha hai','concern'),
('मैंने बिल की पुष्टि की है','ordinary')
]
for label,model,cases in [('intent',intent_model,intent_test),('context',context_model,context_test)]:
    hits=0
    for text,expected in cases:
        p,c=classify(model,text)
        hits+=p==expected
        print(label,repr(text),expected,'->',p,round(c,2))
    print(f'{label}: {hits}/{len(cases)} correct on small synthetic held-out set')
assert analyze('I am expecting a refund of 5000 rupees','A person says I must pay a fee before my refund can be released','send',5000)['level']=='STOP & VERIFY'
assert analyze('I want to pay for groceries at my shop','This is my regular grocery merchant and I verified the bill','send',350,'Demo Grocery','Demo Grocery')['level']=='NO MISMATCH FOUND'
assert analyze('I want to pay my plumber for the repair','I confirmed the repair amount in person','send',2500,'Amit Sharma','Raj Kumar')['level']!='NO MISMATCH FOUND'
print('Safety policy smoke checks passed.')
