"""Local ML prototype: intent + context classification, deterministic reconciliation."""
from normalize import fold, trim
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

# Synthetic, hand-labelled examples; not Paytm data or production fraud labels.
INTENT = {
'receive': [
'I want to receive a refund','I am expecting my money back','Someone is returning my deposit','I need to collect payment from my customer','Please credit the cashback to my account','I am waiting for a reimbursement','My friend will send me money','The seller promised to return the amount','I need to get paid for my work','I am requesting a refund for a cancelled order','I expect a credit into my bank account','I should get my money back','The shop owes me a refund','I am supposed to receive my salary','I am waiting for payment from a buyer','The money should come into my account','mujhe paise wapas chahiye','mere account mein refund aana hai','mujhe payment receive karna hai','mujhe cashback milna hai','dost mujhe paise bhejega','main apne paise wapas lena chahta hoon','mujhe paisa milna hai','refund mere account mein aayega','मुझे पैसे वापस चाहिए','मुझे रिफंड मिलना है','मेरे खाते में पैसे आने हैं','मैं पैसे प्राप्त करना चाहता हूँ','ग्राहक से भुगतान लेना है','मुझे कैशबैक मिलना है','My refund is due today','The merchant will reimburse me'],
'send': [
'I want to send money to my friend','I am paying the shop for groceries','I need to pay my electricity bill','I want to transfer my share of rent','I am purchasing a bus ticket','I need to settle an invoice','I will pay my tuition fee','I am sending my brother some money','I am paying a plumber for repairs','I want to donate to a charity','I plan to repay the money I borrowed','I need to purchase a new phone','I am paying a restaurant bill','I will pay the merchant for this order','I want to transfer money to my own account','I need to send the security deposit','mujhe paise bhejne hain','main dukandaar ko payment karna chahta hoon','bijli ka bill bharna hai','mujhe kiraya dena hai','dost ko paise transfer karne hain','khana kharidne ke liye payment karna hai','fees bharni hai','supplier ko payment dena hai','मुझे पैसे भेजने हैं','मुझे बिजली का बिल भरना है','मैं दुकानदार को भुगतान कर रहा हूँ','मुझे किराया देना है','दोस्त को पैसे ट्रांसफर करने हैं','मुझे फीस देनी है','I am paying for my groceries','I want to pay a vendor'],
'unclear': [
'I do not know what this is','What will happen if I continue','Someone told me to tap this','I am not sure what I am doing','Can you explain this screen','There is a payment request here','I cannot identify the purpose','I have not decided yet','I need some help','This is confusing','I opened an app and saw a screen','I am unsure whether this is a payment','I forgot why I opened this','Please explain these details','I cannot tell if money is coming or going','I am just checking','mujhe samajh nahi aa raha','ye kya hai','main sure nahi hoon','pata nahi kya karna hai','ye screen samjhao','kya hoga agar main karun','mujhe madad chahiye','mujhe nahi pata','मुझे समझ नहीं आ रहा','यह क्या है','मुझे पता नहीं','यह स्क्रीन समझाओ','मैं निश्चित नहीं हूँ','मुझे मदद चाहिए','Not sure about this transaction','I cannot tell what the request means']
}
CONTEXT = {
'concern': [
'A stranger claims to be an official and is pressuring me','They say I must act immediately or my account will close','Someone claims I need to pay a fee to get my refund','I was threatened on a call','The caller is asking for my secret PIN','A random person says I won a reward','They told me not to contact anyone else','The message claims an emergency and demands urgent money','A person is impersonating my bank','I was told to transfer money to verify my account','The caller is insisting I do not hang up','The sender is unknown and the offer sounds too good','They are demanding money to release a prize','A stranger is requesting payment urgently','Someone wants me to install an unknown app','I received an unsolicited call about blocking my account','unknown caller bol raha hai turant paise bhejo','bank officer kehkar dhamki de raha hai','refund lene ke liye fees maang rahe hain','OTP pooch raha hai','jaldi karo warna account band ho jayega','mujhe kisi se baat karne se mana kiya','अनजान व्यक्ति तुरंत पैसे मांग रहा है','कॉल पर धमकी मिल रही है','रिफंड के लिए फीस मांग रहे हैं','वह ओटीपी पूछ रहा है','खाता बंद करने की धमकी दे रहा है','मुझे किसी से बात करने से मना किया'],
'ordinary': [
'I know the shopkeeper and have verified the bill','I checked the invoice from the store','This is my regular grocery merchant','I contacted my friend using their usual number','I am paying rent as agreed in my contract','The electricity bill is shown on the official site','I booked this ticket directly on the official app','I verified the amount with the vendor','I am paying for food at a restaurant','I know the recipient personally','I am settling my monthly bill','I checked the order details independently','I am paying a familiar supplier','There is no pressure I chose this purchase','I confirmed the repair charge in person','I recognise this usual merchant','main dukandaar ko jaanta hoon bill dekh liya hai','ye mera regular kirana store hai','maine official app par bill check kiya','dost ke number par confirm kiya','kiraya har mahine deta hoon','maine invoice verify kiya hai','मैं दुकानदार को जानता हूँ','मैंने बिल देख लिया है','यह मेरा परिचित किराना स्टोर है','मैंने आधिकारिक ऐप पर जांच की है','दोस्त से पुष्टि की है','मैंने चालान की जांच की है']
}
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
