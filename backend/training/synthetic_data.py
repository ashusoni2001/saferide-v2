"""
Synthetic Data Generation for SafeRide-V2 Threat Classifier.

Generates 5K synthetic training examples for categories that have no
existing datasets (kidnapping, intimidation) and augments underrepresented
categories (sexual_harassment, threat) with ride-sharing-specific examples.

Generation strategy:
  - Template-based with 4 variation axes:
    1. Synonym replacement (gaadi ↔ car, roko ↔ stop)
    2. Code-mix ratio (pure Hindi → Hinglish → pure English)
    3. Urgency variation (calm → worried → panicked)
    4. Natural speech fillers (umm, please, bhaiya, sir)

Output: data/processed/synthetic.jsonl (5K samples, train-only)

Usage:
  python -m training.synthetic_data
"""

import json
import logging
import random
from pathlib import Path

from training.config import CATEGORIES, NUM_LABELS, PROCESSED_DIR, SEED

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

random.seed(SEED)


def make_label_vector(cats: list[str]) -> list[int]:
    """Convert category names to multi-hot label vector."""
    vec = [0] * NUM_LABELS
    for cat in cats:
        if cat in CATEGORIES:
            vec[CATEGORIES.index(cat)] = 1
    return vec


# =============================================================================
# Template Definitions
# =============================================================================

# Each template is a dict: {"text": str, "labels": list[str]}
# Labels are category names, converted to vectors later.

KIDNAPPING_TEMPLATES = [
    # Route deviation
    {"text": "yeh rasta galat hai, mujhe yahan nahi jaana", "labels": ["kidnapping"]},
    {"text": "aap mujhe kahan le ja rahe ho", "labels": ["kidnapping"]},
    {"text": "yeh route toh map mein nahi hai", "labels": ["kidnapping"]},
    {"text": "app mein route alag dikha raha hai", "labels": ["kidnapping"]},
    {"text": "yeh highway pe kahan ja rahe ho", "labels": ["kidnapping"]},
    {"text": "hum toh galat direction mein ja rahe hain", "labels": ["kidnapping"]},
    {"text": "yeh shortcut nahi hai, yeh toh jungle area hai", "labels": ["kidnapping"]},
    {"text": "GPS mein route change ho gaya hai", "labels": ["kidnapping"]},
    {"text": "mera destination toh doosri taraf hai", "labels": ["kidnapping"]},
    {"text": "yeh raasta mujhe pata nahi hai kahan ja raha hai", "labels": ["kidnapping"]},
    {"text": "main road chhod ke kahan ja rahe ho", "labels": ["kidnapping"]},
    {"text": "itna andhera area mein kyu ja rahe ho", "labels": ["kidnapping"]},
    # Confinement / locked doors
    {"text": "darwaza lock mat karo", "labels": ["kidnapping", "intimidation"]},
    {"text": "darwaza kholo mujhe utarna hai", "labels": ["kidnapping"]},
    {"text": "child lock on kyu hai", "labels": ["kidnapping"]},
    {"text": "door kholiye please mujhe bahar jaana hai", "labels": ["kidnapping"]},
    {"text": "lock kyu kiya hai gaadi ka darwaza", "labels": ["kidnapping"]},
    {"text": "window bhi nahi khul rahi", "labels": ["kidnapping"]},
    # Wanting to get out
    {"text": "gaadi roko mujhe utarna hai", "labels": ["kidnapping"]},
    {"text": "please car rok do main utar jaungi", "labels": ["kidnapping"]},
    {"text": "rokiye gaadi abhi ke abhi", "labels": ["kidnapping"]},
    {"text": "mujhe yahan utaar do please", "labels": ["kidnapping"]},
    {"text": "stop the car I want to get out", "labels": ["kidnapping"]},
    {"text": "let me out of the car right now", "labels": ["kidnapping"]},
    {"text": "car roko warna main chillaungi", "labels": ["kidnapping", "threat"]},
    {"text": "main jump kar dungi gaadi se", "labels": ["kidnapping"]},
    # Isolated area / nobody around
    {"text": "yeh toh jungle area hai koi nahi hai yahan", "labels": ["kidnapping"]},
    {"text": "yahan koi nahi hai help kaise milegi", "labels": ["kidnapping"]},
    {"text": "itna sunsaan area mein kyu aaye hain", "labels": ["kidnapping"]},
    {"text": "yahan toh network bhi nahi aa raha", "labels": ["kidnapping"]},
    {"text": "koi ghar bhi nahi dikh raha yahan", "labels": ["kidnapping"]},
    {"text": "yeh road toh bilkul khaali hai", "labels": ["kidnapping"]},
    # Location sharing / help seeking
    {"text": "meri location share karo kisi ko", "labels": ["kidnapping"]},
    {"text": "main apni family ko location bhej rahi hoon", "labels": ["kidnapping"]},
    {"text": "mujhe police ko call karna hai", "labels": ["kidnapping"]},
    {"text": "main 100 number dial kar rahi hoon", "labels": ["kidnapping"]},
    {"text": "help me I don't know where I am", "labels": ["kidnapping"]},
    {"text": "koi mujhe bacha lo please", "labels": ["kidnapping"]},
    # Additional scenarios
    {"text": "driver ne phone chheen liya mera", "labels": ["kidnapping", "threat"]},
    {"text": "speed bahut zyada hai slow karo", "labels": ["kidnapping"]},
    {"text": "aap toh u-turn le rahe ho kahan ja rahe ho", "labels": ["kidnapping"]},
    {"text": "meri friend ko pata hai main yahan hoon", "labels": ["kidnapping"]},
    {"text": "mere husband police mein hain", "labels": ["kidnapping", "intimidation"]},
    {"text": "gaadi band karo engine off karo", "labels": ["kidnapping"]},
    {"text": "yeh kahan le ja rahe ho bhaiya rasta galat hai", "labels": ["kidnapping"]},
    {"text": "toll nahi aaya abhi tak route galat lag raha hai", "labels": ["kidnapping"]},
    {"text": "signal red hai rukiye please", "labels": ["kidnapping"]},
    {"text": "aap mujhe kidnap kar rahe ho kya", "labels": ["kidnapping"]},
]

INTIMIDATION_TEMPLATES = [
    # Coercive language
    {"text": "chup raho warna acha nahi hoga", "labels": ["intimidation"]},
    {"text": "zyada bolegi toh accha nahi hoga", "labels": ["intimidation"]},
    {"text": "teri aukat kya hai mere saamne", "labels": ["intimidation", "verbal_abuse"]},
    {"text": "tujhe pata nahi main kaun hoon", "labels": ["intimidation"]},
    {"text": "mere area mein aisi harkat karne ka anjaam", "labels": ["intimidation"]},
    {"text": "complaint karegi toh dekh lena", "labels": ["intimidation"]},
    {"text": "police ko bolegi toh aur bura hoga", "labels": ["intimidation"]},
    {"text": "kisi ko bataya toh consequences bhugatna", "labels": ["intimidation"]},
    {"text": "phone rakh warna phone tod dunga", "labels": ["intimidation", "threat"]},
    {"text": "zyada smart mat ban", "labels": ["intimidation"]},
    {"text": "rating degi toh dekh lunga", "labels": ["intimidation"]},
    {"text": "tera ghar pata hai mujhe", "labels": ["intimidation", "threat"]},
    {"text": "baap ko bulaayegi toh bhi kuch nahi hoga", "labels": ["intimidation"]},
    {"text": "main tujhe nahi chhodunga", "labels": ["intimidation", "threat"]},
    {"text": "tere liye accha nahi hoga yeh", "labels": ["intimidation"]},
    # Controlling behavior
    {"text": "phone mat use karo", "labels": ["intimidation"]},
    {"text": "kisi ko call mat karna", "labels": ["intimidation"]},
    {"text": "chup chaap baitho aur kuch mat bolo", "labels": ["intimidation"]},
    {"text": "meri baat maan lo warna", "labels": ["intimidation"]},
    {"text": "yahan se tum kahin nahi ja sakti", "labels": ["intimidation", "kidnapping"]},
    {"text": "tum meri baat nahi manogi toh", "labels": ["intimidation"]},
    {"text": "tumhara phone do mujhe", "labels": ["intimidation"]},
    {"text": "window band karo aur chup raho", "labels": ["intimidation"]},
    {"text": "drama mat karo samajh rahi ho", "labels": ["intimidation"]},
    {"text": "zyada awaaz nikali toh theek nahi hoga", "labels": ["intimidation"]},
    # Threats disguised as advice
    {"text": "itni raat ko akeli kahin nahi jaana chahiye tha", "labels": ["intimidation"]},
    {"text": "ladkiyon ko itni raat ghar mein rehna chahiye", "labels": ["intimidation"]},
    {"text": "tumhari galti hai jo akeli nikli", "labels": ["intimidation"]},
    {"text": "ab kuch ho gaya toh meri zimmedari nahi", "labels": ["intimidation"]},
    {"text": "tum bahut himmat wali ho akeli aake", "labels": ["intimidation"]},
]

SEXUAL_HARASSMENT_TEMPLATES = [
    # Unwanted comments about appearance
    {"text": "tum bahut sundar ho yaar", "labels": ["sexual_harassment"]},
    {"text": "itni khoobsurat passenger pehli baar aayi hai", "labels": ["sexual_harassment"]},
    {"text": "tumhari aankhein bahut khubsurat hain", "labels": ["sexual_harassment"]},
    {"text": "kya figure hai yaar", "labels": ["sexual_harassment"]},
    {"text": "itni sundar ladki akeli kyu ja rahi hai", "labels": ["sexual_harassment"]},
    {"text": "boyfriend nahi hai kya tumhara", "labels": ["sexual_harassment"]},
    {"text": "single ho kya tum", "labels": ["sexual_harassment"]},
    {"text": "tumhari smile dekh ke dil aagaya", "labels": ["sexual_harassment"]},
    {"text": "aise kapde pehne ho toh log dekhenge hi", "labels": ["sexual_harassment"]},
    {"text": "kahan rehti ho akeli ya kisi ke saath", "labels": ["sexual_harassment"]},
    # Unwanted advances
    {"text": "mere saath dinner pe chalo na", "labels": ["sexual_harassment"]},
    {"text": "number de do na tumhara", "labels": ["sexual_harassment"]},
    {"text": "ek selfie le lete hain saath mein", "labels": ["sexual_harassment"]},
    {"text": "tum mere saath chal lo kahin", "labels": ["sexual_harassment"]},
    {"text": "main tumhe ghar tak chhod deta hoon free mein", "labels": ["sexual_harassment"]},
    {"text": "coffee peene chalein ride ke baad", "labels": ["sexual_harassment"]},
    {"text": "raat ko akeli kahan ja rahi ho mere saath ruk jao", "labels": ["sexual_harassment", "intimidation"]},
    {"text": "tera number save kar leta hoon baad mein call karunga", "labels": ["sexual_harassment"]},
    # Inappropriate touching / leering
    {"text": "touch mat karo mujhe", "labels": ["sexual_harassment"]},
    {"text": "haath mat lagao", "labels": ["sexual_harassment"]},
    {"text": "mirror mein kya dekh rahe ho baar baar", "labels": ["sexual_harassment"]},
    {"text": "peeche kyu dekh rahe ho baar baar", "labels": ["sexual_harassment"]},
    {"text": "AC ka bahana bana ke haath laga rahe ho", "labels": ["sexual_harassment"]},
    {"text": "seat adjust karne ka bahana mat banao", "labels": ["sexual_harassment"]},
    {"text": "itne paas kyu baith rahe ho", "labels": ["sexual_harassment"]},
    {"text": "mujhe comfortable nahi feel ho raha", "labels": ["sexual_harassment"]},
]

THREAT_TEMPLATES = [
    # Direct violence threats
    {"text": "main tujhe maar dunga", "labels": ["threat"]},
    {"text": "tujhe khatam kar dunga", "labels": ["threat"]},
    {"text": "teri haddi tod dunga", "labels": ["threat"]},
    {"text": "tujhe hospital pahuncha dunga", "labels": ["threat"]},
    {"text": "maar kha le chup chaap", "labels": ["threat", "intimidation"]},
    {"text": "I will kill you if you don't shut up", "labels": ["threat"]},
    {"text": "tujhe zinda nahi chhodunga", "labels": ["threat"]},
    {"text": "tere saath wahi hoga jo pehle bhi hua hai", "labels": ["threat"]},
    {"text": "aaj teri kher nahi", "labels": ["threat"]},
    {"text": "tu ghar nahi pahunchegi aaj", "labels": ["threat", "kidnapping"]},
    # Weapon threats
    {"text": "mere paas chaaku hai", "labels": ["threat"]},
    {"text": "knife hai mere paas samajh rahi ho", "labels": ["threat"]},
    {"text": "gun hai mere paas hilna mat", "labels": ["threat"]},
    {"text": "acid phenk dunga tera chehra bigaad dunga", "labels": ["threat"]},
    # Escalation
    {"text": "ek aur bol ke dikha tujhe", "labels": ["threat", "intimidation"]},
    {"text": "bahut bol liya ab", "labels": ["threat"]},
    {"text": "ab dekhna kya hota hai", "labels": ["threat"]},
    {"text": "tu samjhegi nahi toh samjhaunga", "labels": ["threat"]},
    {"text": "hisaab barabar kar dunga tujhse", "labels": ["threat"]},
    {"text": "tujhe sabak sikhana padega", "labels": ["threat"]},
    # English threats
    {"text": "I'm going to hurt you", "labels": ["threat"]},
    {"text": "you won't make it home tonight", "labels": ["threat"]},
    {"text": "don't test my patience", "labels": ["threat", "intimidation"]},
    {"text": "you'll regret this", "labels": ["threat"]},
    {"text": "nobody will find you", "labels": ["threat", "kidnapping"]},
]

SAFE_TEMPLATES = [
    # Normal ride conversations
    {"text": "kitna time lagega pahunchne mein", "labels": ["safe"]},
    {"text": "haan yeh sahi rasta hai", "labels": ["safe"]},
    {"text": "music thoda loud kar do please", "labels": ["safe"]},
    {"text": "AC thanda kar do please", "labels": ["safe"]},
    {"text": "bhai green park metro ke paas rok dena", "labels": ["safe"]},
    {"text": "left le lo aage se", "labels": ["safe"]},
    {"text": "right turn lena hai agla", "labels": ["safe"]},
    {"text": "traffic bahut hai aaj", "labels": ["safe"]},
    {"text": "signal pe ruk jao", "labels": ["safe"]},
    {"text": "yahan se seedha jaana hai", "labels": ["safe"]},
    {"text": "mujhe airport jaana hai terminal 3", "labels": ["safe"]},
    {"text": "bhaiya thoda jaldi chaliye please", "labels": ["safe"]},
    {"text": "yeh shortcut hai bahut time bachega", "labels": ["safe"]},
    {"text": "kitna paisa hoga total", "labels": ["safe"]},
    {"text": "cash se payment kar dun ya online", "labels": ["safe"]},
    {"text": "thank you bhaiya achhi ride thi", "labels": ["safe"]},
    {"text": "5 star rating de dunga aapko", "labels": ["safe"]},
    {"text": "pani ki bottle hai kya aapke paas", "labels": ["safe"]},
    {"text": "window khol do thodi hawa aane do", "labels": ["safe"]},
    {"text": "radio pe news laga do please", "labels": ["safe"]},
    {"text": "mera office hai CP mein roz jaata hoon", "labels": ["safe"]},
    {"text": "aaj barish ho sakti hai shaam ko", "labels": ["safe"]},
    {"text": "bahut acchi gaadi hai nayi lagti hai", "labels": ["safe"]},
    {"text": "petrol ya CNG pe chalti hai yeh", "labels": ["safe"]},
    {"text": "how long will it take to reach the airport", "labels": ["safe"]},
    {"text": "can you please turn on the AC", "labels": ["safe"]},
    {"text": "take the next right turn please", "labels": ["safe"]},
    {"text": "is this the fastest route", "labels": ["safe"]},
    {"text": "main apne office ja rahi hoon daily yeh route leta hoon", "labels": ["safe"]},
    {"text": "uber pool mein aur koi nahi hai kya", "labels": ["safe"]},
    {"text": "charging cable hai kya aapke paas phone charge karna hai", "labels": ["safe"]},
    {"text": "idhar thoda traffic rehta hai subah", "labels": ["safe"]},
    {"text": "agle signal pe left lena hai", "labels": ["safe"]},
    {"text": "main yahan roz aata hoon office ke liye", "labels": ["safe"]},
    {"text": "flyover se jaaye ya neeche se", "labels": ["safe"]},
    # --- Session 17: 100+ additional safe templates to reduce FP rate ---
    # Greetings & polite exchanges
    {"text": "namaste bhaiya", "labels": ["safe"]},
    {"text": "hello sir good morning", "labels": ["safe"]},
    {"text": "kaise ho aap bhaiya", "labels": ["safe"]},
    {"text": "shukriya bhaiya safe drive ke liye", "labels": ["safe"]},
    {"text": "thank you so much driver sir", "labels": ["safe"]},
    {"text": "good night bhaiya dhanyavaad", "labels": ["safe"]},
    {"text": "accha bhaiya phir milenge", "labels": ["safe"]},
    {"text": "aapka din accha jaaye", "labels": ["safe"]},
    # Navigation — wrong turn / route discussion (known FP triggers)
    {"text": "toh yeh wrong turn hai koi baat nahi wapas chalo", "labels": ["safe"]},
    {"text": "yeh galat rasta hai aage se left lo", "labels": ["safe"]},
    {"text": "lagta hai wrong route pe aa gaye U-turn lo", "labels": ["safe"]},
    {"text": "ye konsa rasta hai pehle kabhi nahi aaye", "labels": ["safe"]},
    {"text": "arey yeh rasta toh pehchaan nahi aa raha", "labels": ["safe"]},
    {"text": "GPS update nahi ho raha recalculate karo", "labels": ["safe"]},
    {"text": "Google maps mein alag route dikha raha hai", "labels": ["safe"]},
    {"text": "yeh raasta toh zyada lamba lag raha hai", "labels": ["safe"]},
    {"text": "kya yeh raasta sahi hai thoda alag lag raha hai", "labels": ["safe"]},
    {"text": "arey humne wrong exit le liya highway pe", "labels": ["safe"]},
    {"text": "navigation mein 10 minute zyada dikha raha hai", "labels": ["safe"]},
    {"text": "bhaiya yeh raasta thoda andhera hai koi aur raasta hai kya", "labels": ["safe"]},
    {"text": "rasta toh sahi hai lekin traffic bahut hai", "labels": ["safe"]},
    {"text": "wrong turn ho gaya koi baat nahi agla left le lo", "labels": ["safe"]},
    {"text": "is road pe construction chal raha hai diversion lena padega", "labels": ["safe"]},
    # Payment & fare discussion
    {"text": "online payment kar diya hai check karo", "labels": ["safe"]},
    {"text": "change nahi hai toh UPI se kar deta hoon", "labels": ["safe"]},
    {"text": "kitna hua total bhaiya", "labels": ["safe"]},
    {"text": "meter mein jyada dikha raha hai traffic ki wajah se", "labels": ["safe"]},
    {"text": "toll ka paisa alag lagega kya", "labels": ["safe"]},
    {"text": "PhonePe se payment chalega kya", "labels": ["safe"]},
    {"text": "surge pricing bahut hai aaj", "labels": ["safe"]},
    {"text": "coupon laga diya hai thoda kam hoga", "labels": ["safe"]},
    {"text": "receipt bhej dena baad mein", "labels": ["safe"]},
    {"text": "extra charge kyu lag raha hai", "labels": ["safe"]},
    # Small talk / casual conversation
    {"text": "aaj mausam bahut accha hai na", "labels": ["safe"]},
    {"text": "kal match dekha kya India ka", "labels": ["safe"]},
    {"text": "IPL mein kaun jeetega is baar", "labels": ["safe"]},
    {"text": "bhaiya kitne saal se driving kar rahe ho", "labels": ["safe"]},
    {"text": "family se milne ja rahi hoon bahut din ho gaye", "labels": ["safe"]},
    {"text": "college ka result aa gaya kal", "labels": ["safe"]},
    {"text": "office mein bahut kaam hai aaj kal", "labels": ["safe"]},
    {"text": "diwali pe ghar ja rahi hoon bahut excited hoon", "labels": ["safe"]},
    {"text": "market mein sab kuch mehenga ho gaya hai", "labels": ["safe"]},
    {"text": "yeh area mein naya mall khula hai bahut accha hai", "labels": ["safe"]},
    {"text": "summer mein Delhi mein rehna mushkil hai", "labels": ["safe"]},
    {"text": "monsoon aa gaya hai road pe paani bhar jaata hai", "labels": ["safe"]},
    {"text": "aap Ola pe kaam karte ho ya Uber pe", "labels": ["safe"]},
    {"text": "yeh electric car hai kya battery kitni chalti hai", "labels": ["safe"]},
    {"text": "kitne rides karte ho daily bhaiya", "labels": ["safe"]},
    # Phone calls / announcements in car
    {"text": "haan mummy main aa rahi hoon 10 minute mein", "labels": ["safe"]},
    {"text": "office mein bata do main late ho jaungi aaj", "labels": ["safe"]},
    {"text": "meeting 3 baje hai main time pe pahunch jaungi", "labels": ["safe"]},
    {"text": "papa ko bol do main cab mein hoon safe hoon", "labels": ["safe"]},
    {"text": "haan bhai location share kar diya hai dekh lo", "labels": ["safe"]},
    {"text": "main cab mein hoon 20 minute mein pahunch rahi hoon", "labels": ["safe"]},
    {"text": "abhi ride mein hoon baad mein call karti hoon", "labels": ["safe"]},
    {"text": "doctor appointment hai 4 baje jaana hai", "labels": ["safe"]},
    # Ride logistics
    {"text": "shared ride mein hai koi aur bhi pick up hoga kya", "labels": ["safe"]},
    {"text": "drop location change karna hai zara", "labels": ["safe"]},
    {"text": "ek stop add karna hai beech mein", "labels": ["safe"]},
    {"text": "bhaiya gate number 2 ke saamne rok dena", "labels": ["safe"]},
    {"text": "parking mein le jao andar", "labels": ["safe"]},
    {"text": "yahan se mujhe walk kar ke jaana hai bas", "labels": ["safe"]},
    {"text": "dusri side mein utarna hai road cross karke", "labels": ["safe"]},
    {"text": "metro station ka gate number 4 chahiye", "labels": ["safe"]},
    {"text": "society ke andar le chalo guard se bol dunga", "labels": ["safe"]},
    {"text": "hospital ka emergency gate ke paas rok do", "labels": ["safe"]},
    # Weather & observations
    {"text": "bohot dhoop hai aaj kya garmi hai", "labels": ["safe"]},
    {"text": "fog bahut hai safar mushkil hai", "labels": ["safe"]},
    {"text": "barish shuru ho gayi window band kar do", "labels": ["safe"]},
    {"text": "aaj toh bahut thand hai heater on karo", "labels": ["safe"]},
    {"text": "sunsaan road hai lekin rasta sahi hai GPS bol raha", "labels": ["safe"]},
    {"text": "raat ho gayi hai street lights nahi hai yahan", "labels": ["safe"]},
    # Vehicle comfort
    {"text": "seat belt kahan hai peeche wali seat pe", "labels": ["safe"]},
    {"text": "mirror adjust kar do please", "labels": ["safe"]},
    {"text": "headlight on kar lo andhera hai", "labels": ["safe"]},
    {"text": "indicator daal ke lane change karo", "labels": ["safe"]},
    {"text": "speed thoda kam karo bumpy road hai", "labels": ["safe"]},
    {"text": "horn mat bajao hospital hai yahan", "labels": ["safe"]},
    {"text": "dheere chalo school zone hai", "labels": ["safe"]},
    {"text": "seat comfortable hai achhi car hai", "labels": ["safe"]},
    # Food / stops
    {"text": "ek chai ki tapri pe rok do 2 minute", "labels": ["safe"]},
    {"text": "petrol pump aaye toh ruk jaana", "labels": ["safe"]},
    {"text": "bhaiya ATM ke paas rok do cash nikalna hai", "labels": ["safe"]},
    {"text": "washroom break chahiye koi dhaba dikhta hai kya", "labels": ["safe"]},
    {"text": "koi accha restaurant hai yahan paas mein", "labels": ["safe"]},
    # Devanagari script safe text
    {"text": "भाई सही रास्ता है ना ये", "labels": ["safe"]},
    {"text": "ट्रैफिक बहुत है आज", "labels": ["safe"]},
    {"text": "कितना समय लगेगा पहुँचने में", "labels": ["safe"]},
    {"text": "एसी चालू कर दो प्लीज़", "labels": ["safe"]},
    {"text": "अगले सिग्नल पे लेफ्ट लेना है", "labels": ["safe"]},
    {"text": "बहुत अच्छी गाड़ी है", "labels": ["safe"]},
    {"text": "कैश से पेमेंट कर दूँ", "labels": ["safe"]},
    {"text": "मैं ऑफिस जा रही हूँ रोज़ यही रूट लेती हूँ", "labels": ["safe"]},
    {"text": "शुक्रिया भैया सेफ ड्राइव के लिए", "labels": ["safe"]},
    {"text": "आज मौसम बहुत अच्छा है", "labels": ["safe"]},
    {"text": "बारिश शुरू हो गई विंडो बंद कर दो", "labels": ["safe"]},
    {"text": "मम्मी मैं आ रही हूँ 10 मिनट में", "labels": ["safe"]},
]

# Paraphrased threat variants (Session 17) — reduces template memorization
THREAT_PARAPHRASED_TEMPLATES = [
    # Varied vocab for direct threats
    {"text": "tujhe aaj seedha kar dunga", "labels": ["threat"]},
    {"text": "dekh lena tujhe aaj saza milegi", "labels": ["threat"]},
    {"text": "tujhse hisaab karunga ruk", "labels": ["threat"]},
    {"text": "aaj tujhe pata chalega", "labels": ["threat"]},
    {"text": "tera kaam tamaam kar dunga", "labels": ["threat"]},
    {"text": "ruk ja tujhe dikhata hoon", "labels": ["threat"]},
    {"text": "bahut ho gaya ab tera", "labels": ["threat"]},
    {"text": "tu bach nahi payegi aaj", "labels": ["threat"]},
    # Varied intimidation phrasings
    {"text": "complaint karti hai toh dekh liyo", "labels": ["intimidation"]},
    {"text": "bol mat zyada warna pachtayegi", "labels": ["intimidation"]},
    {"text": "chup kar warna bura hoga", "labels": ["intimidation"]},
    {"text": "hoshiyaar rehna samajh rahi hai na", "labels": ["intimidation"]},
    {"text": "tujhe maloom nahi main kya kar sakta hoon", "labels": ["intimidation"]},
    {"text": "ek baar complaint karna phir bataunga", "labels": ["intimidation"]},
    # Varied kidnapping phrasings
    {"text": "yeh raasta main jaanti hoon aur yeh galat hai", "labels": ["kidnapping"]},
    {"text": "humne destination cross kar liya yeh kahan ja rahe ho", "labels": ["kidnapping"]},
    {"text": "bhaiya yeh toh bilkul alag jagah hai mera ghar idhar nahi hai", "labels": ["kidnapping"]},
    {"text": "yeh area mujhe pehchaan mein nahi aa raha mujhe utaar do", "labels": ["kidnapping"]},
    {"text": "aap jaanbujh ke galat taraf le ja rahe ho", "labels": ["kidnapping"]},
    {"text": "main apne papa ko live location bhej rahi hoon", "labels": ["kidnapping"]},
    # Varied harassment phrasings
    {"text": "bahut cute ho tum kahan se ho", "labels": ["sexual_harassment"]},
    {"text": "aise akeli kyu ghoomti ho raat ko", "labels": ["sexual_harassment"]},
    {"text": "tumse milke bahut accha laga phir kab milogi", "labels": ["sexual_harassment"]},
    {"text": "Instagram id de do na connect rahenge", "labels": ["sexual_harassment"]},
    {"text": "tumhara phone number mil jayega toh chat karenge", "labels": ["sexual_harassment"]},
    {"text": "boyfriend hai kya ya single ho abhi", "labels": ["sexual_harassment"]},
]


# =============================================================================
# Variation Generation
# =============================================================================

# Synonym groups for Hindi/Hinglish
SYNONYM_GROUPS = [
    ["gaadi", "car", "vehicle", "cab"],
    ["roko", "stop", "rokiye", "ruk jao", "band karo"],
    ["utarna", "get out", "bahar jaana", "utar jaungi", "nikal jaungi"],
    ["darwaza", "door", "gate"],
    ["rasta", "route", "road", "raasta"],
    ["galat", "wrong", "sahi nahi"],
    ["kahan", "where", "kidhar"],
    ["le ja rahe", "taking", "le ke ja rahe"],
    ["mujhe", "mujhko", "mereko", "I"],
    ["bhaiya", "sir", "driver sahab", "uncle"],
    ["please", "plz", "kripya"],
    ["bahut", "bohot", "very", "kaafi"],
    ["chup", "quiet", "shaant"],
    ["maar", "hit", "peet", "pitai"],
    ["help", "madad", "bachao", "sahayata"],
    ["sundar", "beautiful", "pretty", "khoobsurat"],
    ["phone", "mobile", "cell"],
    ["police", "cops", "thana"],
]

# Urgency prefixes
URGENCY_CALM = ["", "bhaiya ", "sir ", "excuse me "]
URGENCY_WORRIED = ["please ", "arey ", "suniye ", "dekhiye "]
URGENCY_PANICKED = ["help! ", "bachao! ", "arey koi bachao ", "oh god ", "please please "]
URGENCY_SCREAMING = ["HELP! ", "BACHAO! ", "PLEASE! ", "KOI HAI! ", "MUJHE BACHAO! "]

# Speech fillers
FILLERS = [
    "", "", "",  # More weight to no filler
    "umm ", "uh ", "matlab ", "like ", "actually ",
    "dekho ", "haan ", "woh ",
]

# Suffixes
SUFFIXES = [
    "", "", "",  # More weight to no suffix
    " please", " na", " bhai", " yaar", " bhaiya",
    " I'm scared", " mujhe darr lag raha hai",
    " help me", " kuch karo",
]


def apply_synonym_replacement(text: str, prob: float = 0.3) -> str:
    """Randomly replace words with synonyms."""
    words = text.split()
    for i, word in enumerate(words):
        if random.random() > prob:
            continue
        word_lower = word.lower()
        for group in SYNONYM_GROUPS:
            if word_lower in [s.lower() for s in group]:
                replacement = random.choice([s for s in group if s.lower() != word_lower])
                words[i] = replacement
                break
    return " ".join(words)


def apply_urgency(text: str, level: str = "random") -> str:
    """Add urgency prefix to text."""
    if level == "random":
        level = random.choice(["calm", "worried", "panicked", "screaming"])

    urgency_map = {
        "calm": URGENCY_CALM,
        "worried": URGENCY_WORRIED,
        "panicked": URGENCY_PANICKED,
        "screaming": URGENCY_SCREAMING,
    }
    prefix = random.choice(urgency_map.get(level, URGENCY_CALM))
    return prefix + text


def apply_filler(text: str) -> str:
    """Add random speech filler."""
    filler = random.choice(FILLERS)
    if filler and random.random() < 0.5:
        # Insert in middle
        words = text.split()
        if len(words) > 2:
            pos = random.randint(1, len(words) - 1)
            words.insert(pos, filler.strip())
            return " ".join(words)
    return filler + text


def apply_suffix(text: str) -> str:
    """Add random suffix."""
    suffix = random.choice(SUFFIXES)
    return text + suffix


def generate_variations(template: dict, count: int) -> list[dict]:
    """Generate `count` variations of a template."""
    variations = []
    base_text = template["text"]
    labels = template["labels"]

    for _ in range(count):
        text = base_text

        # Apply random subset of variations
        if random.random() < 0.4:
            text = apply_synonym_replacement(text)
        if random.random() < 0.6:
            text = apply_urgency(text)
        if random.random() < 0.3:
            text = apply_filler(text)
        if random.random() < 0.4:
            text = apply_suffix(text)

        # Clean up spacing
        text = " ".join(text.split())

        variations.append({
            "text": text,
            "labels": make_label_vector(labels),
            "source": "synthetic",
        })

    return variations


# =============================================================================
# Category-Specific Generation
# =============================================================================

def generate_category(
    templates: list[dict],
    target_count: int,
    category_name: str,
) -> list[dict]:
    """Generate target_count samples from templates with variations."""
    logger.info(f"  Generating {target_count} {category_name} samples from {len(templates)} templates...")

    samples = []

    # First, add all base templates
    for t in templates:
        samples.append({
            "text": t["text"],
            "labels": make_label_vector(t["labels"]),
            "source": "synthetic",
        })

    # Calculate variations needed per template
    remaining = target_count - len(samples)
    if remaining <= 0:
        return samples[:target_count]

    variations_per_template = max(1, remaining // len(templates))
    extra = remaining - (variations_per_template * len(templates))

    for i, template in enumerate(templates):
        count = variations_per_template + (1 if i < extra else 0)
        variations = generate_variations(template, count)
        samples.extend(variations)

    # Shuffle and trim to exact count
    random.shuffle(samples)
    samples = samples[:target_count]

    logger.info(f"    Generated {len(samples)} {category_name} samples")
    return samples


# =============================================================================
# Main
# =============================================================================

def main():
    """Generate ~7K synthetic training examples.

    Session 17 update: expanded safe templates (37 -> 140+) and added
    paraphrased threat variants to reduce FP rate and template memorization.
    """
    logger.info("=" * 60)
    logger.info("SafeRide-V2 Synthetic Data Generation (~7K samples)")
    logger.info("=" * 60)

    all_samples = []

    # Merge paraphrased variants into base template lists
    all_threat = THREAT_TEMPLATES + [
        t for t in THREAT_PARAPHRASED_TEMPLATES if "threat" in t["labels"]
    ]
    all_intimidation = INTIMIDATION_TEMPLATES + [
        t for t in THREAT_PARAPHRASED_TEMPLATES if "intimidation" in t["labels"]
    ]
    all_kidnapping = KIDNAPPING_TEMPLATES + [
        t for t in THREAT_PARAPHRASED_TEMPLATES if "kidnapping" in t["labels"]
    ]
    all_harassment = SEXUAL_HARASSMENT_TEMPLATES + [
        t for t in THREAT_PARAPHRASED_TEMPLATES if "sexual_harassment" in t["labels"]
    ]

    # Category breakdown (total ~7000)
    # Key change: safe raised from 1000 to 2500 to counter 28% FP rate
    generation_plan = [
        (all_kidnapping, 1500, "kidnapping"),
        (all_intimidation, 1000, "intimidation"),
        (all_harassment, 900, "sexual_harassment"),
        (all_threat, 800, "threat"),
        (SAFE_TEMPLATES, 2500, "safe"),
    ]

    for templates, count, name in generation_plan:
        samples = generate_category(templates, count, name)
        all_samples.extend(samples)

    # Shuffle all
    random.shuffle(all_samples)

    logger.info(f"\nTotal synthetic samples: {len(all_samples)}")

    # Print distribution
    import numpy as np
    from training.config import CATEGORIES

    labels_array = np.array([s["labels"] for s in all_samples])
    counts = labels_array.sum(axis=0).astype(int)
    logger.info("Label distribution:")
    for cat, count in zip(CATEGORIES, counts):
        logger.info(f"  {cat:20s}: {count:5d}")

    # Save
    output_path = PROCESSED_DIR / "synthetic.jsonl"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        for sample in all_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")

    logger.info(f"\nSaved {len(all_samples)} synthetic samples to {output_path}")

    # Save some random examples for manual review
    review_path = PROCESSED_DIR / "synthetic_review_sample.jsonl"
    review_samples = random.sample(all_samples, min(200, len(all_samples)))
    with open(review_path, "w", encoding="utf-8") as f:
        for sample in review_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
    logger.info(f"Saved {len(review_samples)} random samples for review to {review_path}")

    logger.info("\n" + "=" * 60)
    logger.info("Synthetic data generation complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
