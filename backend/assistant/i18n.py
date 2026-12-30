"""
Siri language pack: English (en), Hindi (hi), Telugu (te).

How it works
  1. detect_language()  -> from the script (Devanagari / Telugu) or romanised words ("bukhar", "jvaram").
  2. expand()           -> appends the English meaning of any Hindi/Telugu words found, so the same
                           English rules in knowledge.py work for every language.
  3. Replies are built from the templates below in the patient's language.

Medicine and doctor names stay in English (that's how they're printed on packs and prescriptions).
Translations were written carefully but should be reviewed by a native speaker before real use.
"""
import re

LANGUAGES = {"en": "English", "hi": "हिन्दी", "te": "తెలుగు"}
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
TELUGU = re.compile(r"[\u0C00-\u0C7F]")

# (word as the patient may write it, English meaning). Native script is matched as a substring;
# romanised words are matched as whole words.
SYNONYMS = {
    "hi": [
        # emergencies
        ("सीने में दर्द", "chest pain"), ("छाती में दर्द", "chest pain"), ("सीने में जकड़न", "chest tightness"),
        ("सांस नहीं", "cannot breathe"), ("साँस नहीं", "cannot breathe"), ("सांस लेने में तकलीफ", "difficulty breathing"),
        ("साँस लेने में तकलीफ", "difficulty breathing"), ("सांस फूल", "shortness of breath"), ("बेहोश", "unconscious"),
        ("लकवा", "stroke"), ("बहुत खून", "bleeding heavily"), ("खून नहीं रुक", "won't stop bleeding"), ("दौरा पड़", "seizure"),
        ("ज़हर", "poisoning"), ("जहर", "poisoning"), ("खून की उल्टी", "vomiting blood"),
        ("आत्महत्या", "suicide"), ("मरना चाहता", "want to die"), ("मरना चाहती", "want to die"), ("जीना नहीं चाहता", "want to die"),
        ("जीना नहीं चाहती", "want to die"), ("खुद को नुकसान", "self harm"),
        ("seene me dard", "chest pain"), ("seene mein dard", "chest pain"), ("chhati me dard", "chest pain"),
        ("chest me dard", "chest pain"), ("saans nahi", "cannot breathe"), ("sans nahi", "cannot breathe"),
        ("saans lene me", "difficulty breathing"), ("behosh", "unconscious"), ("aatmahatya", "suicide"),
        ("atmahatya", "suicide"), ("marna chahta", "want to die"), ("marna chahti", "want to die"),
        # symptoms
        ("बुखार", "fever"), ("सिर दर्द", "headache"), ("सिरदर्द", "headache"), ("सर दर्द", "headache"),
        ("खांसी", "cough"), ("खाँसी", "cough"), ("जुकाम", "cold"), ("ज़ुकाम", "cold"), ("सर्दी", "cold"), ("छींक", "sneezing"),
        ("नाक बंद", "blocked nose"), ("गले में खराश", "sore throat"), ("गला दर्द", "sore throat"), ("गले में दर्द", "sore throat"),
        ("बदन दर्द", "body pain"), ("शरीर में दर्द", "body pain"), ("शरीर दर्द", "body pain"), ("कमर दर्द", "back pain"),
        ("पीठ दर्द", "back pain"), ("घुटन", "knee pain"), ("घुटने", "knee pain"), ("जोड़ों में दर्द", "joint pain"),
        ("जोड़ों का दर्द", "joint pain"), ("हड्डी", "bone"), ("मोच", "sprain"), ("गर्दन में दर्द", "neck pain"),
        ("पेट दर्द", "stomach"), ("पेट में दर्द", "stomach"), ("एसिडिटी", "acidity"), ("गैस", "gas"), ("सीने में जलन", "heartburn"),
        ("अपच", "indigestion"), ("दस्त", "loose motion"), ("उल्टी", "vomiting"), ("पानी की कमी", "dehydration"),
        ("खुजली", "itching"), ("चकत्ते", "rash"), ("दाने", "rash"), ("मुंहासे", "acne"), ("मुँहासे", "acne"),
        ("बाल झड़", "hair fall"), ("रूखी त्वचा", "dry skin"), ("त्वचा", "skin"), ("आंख", "eye"), ("आँख", "eye"),
        ("धुंधला", "blurry"), ("कान में", "ear"), ("कान दर्द", "ear"), ("कान से", "ear"), ("दांत", "tooth"), ("दाँत", "tooth"), ("मसूड़", "gum"), ("चक्कर", "dizziness"),
        ("माइग्रेन", "migraine"), ("सुन्न", "numbness"), ("शुगर", "sugar"), ("मधुमेह", "diabetes"), ("डायबिटीज", "diabetes"),
        ("थायराइड", "thyroid"), ("बीपी", "blood pressure"), ("रक्तचाप", "blood pressure"), ("दिल", "heart"),
        ("धड़कन", "palpitation"), ("पीरियड", "period"), ("माहवारी", "period"), ("गर्भ", "pregnant"), ("प्रेग्नेंट", "pregnant"),
        ("बच्चा", "child"), ("बच्चे", "child"), ("बच्ची", "child"), ("बेटा", "my son"), ("बेटी", "my daughter"),
        ("चोट", "minor injury"), ("कट गया", "cut"), ("घाव", "wound"), ("कमज़ोरी", "weakness"), ("कमजोरी", "weakness"),
        ("थकान", "tiredness"), ("विटामिन", "vitamin"), ("दर्द", "pain"),
        ("bukhar", "fever"), ("bukhaar", "fever"), ("sir dard", "headache"), ("sar dard", "headache"), ("khansi", "cough"),
        ("khaansi", "cough"), ("zukam", "cold"), ("jukam", "cold"), ("sardi", "cold"), ("gala dard", "sore throat"),
        ("gale me dard", "sore throat"), ("badan dard", "body pain"), ("kamar dard", "back pain"), ("ghutne", "knee pain"),
        ("jodon me dard", "joint pain"), ("pet dard", "stomach"), ("pet me dard", "stomach"), ("dast", "loose motion"),
        ("ulti", "vomiting"), ("khujli", "itching"), ("baal jhad", "hair fall"), ("aankh", "eye"), ("daant", "tooth"),
        ("chakkar", "dizziness"), ("kamzori", "weakness"), ("thakan", "tiredness"), ("chot", "minor injury"),
        # intents
        ("दवा", "medicine"), ("दवाई", "medicine"), ("दवाइयाँ", "medicine"), ("दवाइयां", "medicine"), ("क्या लूं", "what should i take"),
        ("क्या लूँ", "what should i take"), ("कौन सा डॉक्टर", "which doctor"), ("किस डॉक्टर", "which doctor"),
        ("कौनसा डॉक्टर", "which doctor"), ("डॉक्टर को दिखा", "see a doctor"), ("पर्ची", "prescription"), ("नुस्खा", "prescription"),
        ("प्रिस्क्रिप्शन", "prescription"), ("पिछली", "last"), ("जोड़", "add"), ("कार्ट", "cart"),
        ("मेरा ऑर्डर", "my order"), ("ऑर्डर कहाँ", "where is my order"), ("ऑर्डर कहां", "where is my order"),
        ("मेरी अपॉइंटमेंट", "my appointment"), ("मेरा अपॉइंटमेंट", "my appointment"), ("अगली अपॉइंटमेंट", "next appointment"),
        ("कैसे बुक", "how to book"), ("बुक कैसे", "how to book"), ("रद्द", "cancel"), ("कैंसल", "cancel"), ("रिफंड", "refund"),
        ("पैसे वापस", "refund"), ("पेमेंट", "payment"), ("भुगतान", "payment"), ("डिलीवरी", "delivery"),
        ("कैश ऑन डिलीवरी", "cash on delivery"), ("हेल्थ प्रोफ़ाइल", "health profile"), ("हेल्थ प्रोफाइल", "health profile"),
        ("रेटिंग", "rate doctor"), ("फीडबैक", "feedback"), ("पासवर्ड", "password"), ("नमस्ते", "hello"), ("नमस्कार", "hello"),
        ("dawai", "medicine"), ("dawa", "medicine"), ("kaun sa doctor", "which doctor"), ("kis doctor", "which doctor"),
        ("parchi", "prescription"), ("pichli", "last"), ("jodo", "add"), ("mera order", "my order"),
        ("order kahan", "where is my order"), ("namaste", "hello"),
    ],
    "te": [
        # emergencies
        ("ఛాతీ నొప్పి", "chest pain"), ("ఛాతి నొప్పి", "chest pain"), ("గుండె నొప్పి", "chest pain"),
        ("ఊపిరి ఆడటం లేదు", "cannot breathe"), ("ఊపిరి ఆడట్లేదు", "cannot breathe"), ("శ్వాస తీసుకోవడం కష్టం", "difficulty breathing"),
        ("ఆయాసం", "shortness of breath"), ("స్పృహ తప్పి", "unconscious"), ("స్పృహ లేదు", "unconscious"), ("పక్షవాతం", "stroke"),
        ("రక్తం ఆగడం లేదు", "won't stop bleeding"), ("మూర్ఛ", "seizure"), ("విషం", "poisoning"), ("రక్తం వాంతి", "vomiting blood"),
        ("ఆత్మహత్య", "suicide"), ("చనిపోవాలని", "want to die"), ("బతకాలని లేదు", "want to die"),
        ("chathi noppi", "chest pain"), ("chaati noppi", "chest pain"), ("gunde noppi", "chest pain"),
        ("oopiri aadatledu", "cannot breathe"), ("upiri adatledu", "cannot breathe"), ("chanipovalani", "want to die"),
        # symptoms
        ("జ్వరం", "fever"), ("తలనొప్పి", "headache"), ("తల నొప్పి", "headache"), ("దగ్గు", "cough"), ("జలుబు", "cold"),
        ("తుమ్ములు", "sneezing"), ("ముక్కు దిబ్బడ", "blocked nose"), ("గొంతు నొప్పి", "sore throat"), ("గొంతు", "throat"),
        ("ఒళ్ళు నొప్పులు", "body pain"), ("ఒంటి నొప్పులు", "body pain"), ("ఒళ్లు నొప్పులు", "body pain"), ("నడుము నొప్పి", "back pain"),
        ("వెన్ను నొప్పి", "back pain"), ("మోకాలు", "knee pain"), ("మోకాళ్ళు", "knee pain"), ("కీళ్ల నొప్పి", "joint pain"),
        ("కీళ్ళ నొప్పులు", "joint pain"), ("ఎముక", "bone"), ("బెణుకు", "sprain"), ("మెడ నొప్పి", "neck pain"),
        ("కడుపు నొప్పి", "stomach"), ("కడుపులో", "stomach"), ("గ్యాస్", "gas"), ("ఎసిడిటీ", "acidity"), ("గుండెల్లో మంట", "heartburn"),
        ("అజీర్ణం", "indigestion"), ("విరేచనాలు", "loose motion"), ("వాంతులు", "vomiting"), ("వాంతి", "vomiting"),
        ("దురద", "itching"), ("దద్దుర్లు", "rash"), ("మొటిమలు", "acne"), ("జుట్టు రాలడం", "hair fall"), ("పొడి చర్మం", "dry skin"),
        ("చర్మం", "skin"), ("కన్ను", "eye"), ("కళ్ళు", "eye"), ("కంటి", "eye"), ("మసకబారడం", "blurry"), ("చెవి", "ear"),
        ("పన్ను", "tooth"), ("పళ్ళు", "tooth"), ("చిగుళ్ళు", "gum"), ("తల తిరగడం", "dizziness"), ("కళ్ళు తిరగడం", "dizziness"),
        ("మైగ్రేన్", "migraine"), ("తిమ్మిరి", "numbness"), ("షుగర్", "sugar"), ("మధుమేహం", "diabetes"), ("థైరాయిడ్", "thyroid"),
        ("బీపీ", "blood pressure"), ("రక్తపోటు", "blood pressure"), ("గుండె", "heart"), ("దడ", "palpitation"),
        ("పీరియడ్స్", "period"), ("నెలసరి", "period"), ("గర్భం", "pregnant"), ("గర్భవతి", "pregnant"), ("ప్రెగ్నెంట్", "pregnant"),
        ("పిల్లలు", "child"), ("పిల్లాడు", "child"), ("బిడ్డ", "child"), ("మా పాప", "child"), ("మా బాబు", "child"), ("పాపకు", "child"), ("బాబుకు", "child"),
        ("గాయం", "wound"), ("దెబ్బ", "minor injury"), ("తెగింది", "cut"), ("నీరసం", "weakness"), ("అలసట", "tiredness"),
        ("విటమిన్", "vitamin"), ("నొప్పి", "pain"),
        ("jvaram", "fever"), ("jwaram", "fever"), ("talanoppi", "headache"), ("tala noppi", "headache"), ("daggu", "cough"),
        ("jalubu", "cold"), ("gontu noppi", "sore throat"), ("ollu noppulu", "body pain"), ("nadumu noppi", "back pain"),
        ("mokalu", "knee pain"), ("kadupu noppi", "stomach"), ("virechanalu", "loose motion"), ("vanthulu", "vomiting"),
        ("durada", "itching"), ("neerasam", "weakness"),
        # intents
        ("మందు", "medicine"), ("మందులు", "medicine"), ("ఏం వేసుకోవాలి", "what should i take"), ("ఏమి వేసుకోవాలి", "what should i take"),
        ("ఏ డాక్టర్", "which doctor"), ("ఏ వైద్యుడు", "which doctor"), ("ఎవరిని సంప్రదించాలి", "which doctor"),
        ("ప్రిస్క్రిప్షన్", "prescription"), ("చీటీ", "prescription"), ("చివరి", "last"), ("జోడించు", "add"), ("కార్ట్", "cart"),
        ("నా ఆర్డర్", "my order"), ("ఆర్డర్ ఎక్కడ", "where is my order"), ("నా అపాయింట్మెంట్", "my appointment"),
        ("తదుపరి అపాయింట్మెంట్", "next appointment"), ("ఎలా బుక్", "how to book"), ("బుక్ చేయడం ఎలా", "how to book"),
        ("రద్దు", "cancel"), ("క్యాన్సిల్", "cancel"), ("రీఫండ్", "refund"), ("డబ్బు తిరిగి", "refund"), ("పేమెంట్", "payment"),
        ("చెల్లింపు", "payment"), ("డెలివరీ", "delivery"), ("క్యాష్ ఆన్ డెలివరీ", "cash on delivery"),
        ("హెల్త్ ప్రొఫైల్", "health profile"), ("రేటింగ్", "rate doctor"), ("ఫీడ్‌బ్యాక్", "feedback"), ("పాస్‌వర్డ్", "password"),
        ("నమస్కారం", "hello"), ("నమస్తే", "hello"),
        ("mandu", "medicine"), ("mandulu", "medicine"), ("ye doctor", "which doctor"), ("chivari", "last"),
        ("naa order", "my order"), ("namaskaram", "hello"),
    ],
}


def _is_native(term):
    return bool(DEVANAGARI.search(term) or TELUGU.search(term))


def _found(text, term):
    if _is_native(term):
        return term in text
    return re.search(rf"\b{re.escape(term)}\b", text) is not None


def detect_language(text, preferred="auto"):
    """Patient's chosen language wins; in 'auto' we look at the script, then romanised words."""
    if preferred in ("en", "hi", "te"):
        return preferred
    if TELUGU.search(text or ""):
        return "te"
    if DEVANAGARI.search(text or ""):
        return "hi"
    lowered = (text or "").lower()
    scores = {
        lang: sum(1 for term, _ in pairs if not _is_native(term) and _found(lowered, term)) for lang, pairs in SYNONYMS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "en"


def expand(text):
    """Lower-case the message and append English meanings of Hindi/Telugu words."""
    lowered = (text or "").lower()
    extra = []
    for pairs in SYNONYMS.values():
        for term, meaning in pairs:
            if _found(lowered, term) and meaning not in extra:
                extra.append(meaning)
    return lowered + (" || " + " ; ".join(extra) if extra else "")


# --------------------------------------------------------------------------- reply templates
STRINGS = {
    "en": {
        "self_harm": "I'm really sorry you're feeling this way. You don't have to go through it alone. Please talk to someone right now: call **{mental}** or **112** if you're in immediate danger. If you can, reach out to someone you trust and let them know how you're feeling.",
        "emergency": "⚠️ This could be a medical emergency. **Call 112** or **108** for an ambulance now, or go to the nearest emergency department. Don't wait for an appointment.",
        "er_hospital": "{name} (24x7 emergency) · {phone}",
        "login_for_rx": "Please log in with your patient account and I'll read your prescription.",
        "no_rx": "I couldn't find a prescription from a MediBook consultation yet. Tap the 📎 button to attach a photo of your prescription, or type the medicine names here.",
        "origin_attached": "your attached prescription",
        "origin_last": "your prescription from {doctor} ({date})",
        "rx_no_match": "I read {origin} but couldn't match any medicines in our pharmacy. If it's a photo, try a clearer, well-lit picture, or type the medicine names.",
        "rx_saw": "I saw: {items}",
        "rx_found_one": "I found **1 medicine** from {origin}. Check the list, adjust quantities and tap **Add to cart**.",
        "rx_found_many": "I found **{n} medicines** from {origin}. Check the list, adjust quantities and tap **Add to cart**.",
        "rx_note": " Items marked Rx need the original prescription at delivery.",
        "rx_missing": "Not available in our store: {items}.",
        "rx_login_link": "Log in to add these to your cart",
        "appts_login": "Log in to your patient account and I'll show your appointments.",
        "appts_none": "You don't have any upcoming appointments. Want me to help you find a doctor?",
        "appts_header": "Here are your upcoming appointments:",
        "appt_line": "- **{doctor}**, {date} at {time} · {hospital} ({status})",
        "orders_login": "Log in to your patient account and I'll track your orders.",
        "orders_none": "You haven't placed any medicine orders yet.",
        "orders_header": "Your latest orders:",
        "order_line": "- Order **#{id}** · {items} item(s) · ₹{total} · **{status}**",
        "child_note": "For children, medicine doses depend on age and weight, so I won't suggest medicines here. **A paediatrician is the right doctor.**",
        "pregnancy_note": "During pregnancy or breastfeeding, please don't take any medicine without your doctor's advice. **A gynaecologist is the right doctor.**",
        "otc_intro": "For {labels}, these over-the-counter items from our pharmacy can help:",
        "and": " and ",
        "tip": "💡 {advice} See a doctor for {see_doctor}.",
        "if_not_improve": "If it doesn't improve, see a **{title}**. Top-rated{where}:",
        "right_doctor": "A **{title}** is the right doctor for this. Top-rated{where}:",
        "where": " in {city}",
        "all_doctors": "All {spec} doctors",
        "syrup_diabetes": "You have diabetes (choose a sugar-free syrup; ask the pharmacist).",
        "skipped_allergy": "I skipped **{name}** because your profile lists an allergy to {word}.",
        "skipped_condition": "I skipped **{name}** because it isn't advised with {reason}.",
        "skipped_pregnancy": "I skipped **{name}** because it isn't advised during pregnancy.",
        "hello": "Hi{name}! I'm {assistant}, your MediBook assistant. ",
        "capabilities": "I can help you:\n- find the right doctor for your symptoms\n- suggest common over-the-counter medicines\n- add medicines from your prescription to the cart\n- track your orders and appointments",
        "fallback": "Sorry, I didn't quite get that. Try describing your symptoms (e.g. *“knee pain for a week”*), ask about bookings, payments or orders, or attach a prescription with 📎.",
        "footer": "Use as directed on the pack or by your pharmacist. This is general guidance, not a diagnosis. See a doctor if symptoms last more than 3 days, get worse, or you're unsure.",
        "image_basic": "I couldn't read that image in basic mode. Please type the medicine names from your prescription, or tap **Use my last prescription**.",
        "disclaimer": "Siri gives general guidance, not a diagnosis. In an emergency call 112.",
        "quick_default": ["Which doctor should I see for knee pain?", "I have fever and headache", "Add medicines from my last prescription", "Where is my order?"],
        "quick_after": ["How do I book an appointment?", "Add medicines from my last prescription"],
        "quick_find": ["Which doctor should I see for fever?"],
        "reasons": {"kidney_disease": "kidney disease", "heart_disease": "heart disease", "hypertension": "high blood pressure", "asthma": "asthma"},
        "status": {"placed": "Placed", "shipped": "Shipped", "delivered": "Delivered", "cancelled": "Cancelled", "confirmed": "Confirmed", "pending_payment": "Payment pending"},
        "links": {},
    },
    "hi": {
        "self_harm": "मुझे बहुत दुख है कि आप ऐसा महसूस कर रहे हैं। आप इसमें अकेले नहीं हैं। कृपया अभी किसी से बात करें: **{mental}** पर कॉल करें, या अगर आप तुरंत खतरे में हैं तो **112** पर कॉल करें। हो सके तो किसी भरोसेमंद व्यक्ति को बताएं कि आप कैसा महसूस कर रहे हैं।",
        "emergency": "⚠️ यह मेडिकल इमरजेंसी हो सकती है। अभी **112** या एम्बुलेंस के लिए **108** पर कॉल करें, या सबसे नज़दीकी इमरजेंसी विभाग जाएं। अपॉइंटमेंट का इंतज़ार न करें।",
        "er_hospital": "{name} (24x7 इमरजेंसी) · {phone}",
        "login_for_rx": "कृपया अपने पेशेंट अकाउंट से लॉग इन करें, फिर मैं आपकी पर्ची पढ़ दूँगी।",
        "no_rx": "मुझे अभी तक MediBook कंसल्टेशन की कोई पर्ची नहीं मिली। अपनी पर्ची की फ़ोटो जोड़ने के लिए 📎 बटन दबाएं, या दवाइयों के नाम यहाँ लिखें।",
        "origin_attached": "आपकी भेजी गई पर्ची",
        "origin_last": "{doctor} की पर्ची ({date})",
        "rx_no_match": "मैंने {origin} पढ़ी, लेकिन हमारी फ़ार्मेसी में कोई दवा मेल नहीं खाई। अगर यह फ़ोटो है तो साफ़ और रोशनी वाली फ़ोटो भेजें, या दवाइयों के नाम लिखें।",
        "rx_saw": "मुझे यह दिखा: {items}",
        "rx_found_one": "{origin} में मुझे **1 दवा** मिली। सूची देखें, मात्रा बदलें और **कार्ट में जोड़ें** दबाएं।",
        "rx_found_many": "{origin} में मुझे **{n} दवाइयाँ** मिलीं। सूची देखें, मात्रा बदलें और **कार्ट में जोड़ें** दबाएं।",
        "rx_note": " Rx वाली दवाइयों के लिए डिलीवरी के समय असली पर्ची दिखानी होगी।",
        "rx_missing": "हमारे स्टोर में उपलब्ध नहीं: {items}।",
        "rx_login_link": "कार्ट में जोड़ने के लिए लॉग इन करें",
        "appts_login": "अपने पेशेंट अकाउंट से लॉग इन करें, फिर मैं आपकी अपॉइंटमेंट दिखाऊँगी।",
        "appts_none": "आपकी कोई आने वाली अपॉइंटमेंट नहीं है। क्या मैं डॉक्टर ढूँढने में मदद करूँ?",
        "appts_header": "आपकी आने वाली अपॉइंटमेंट:",
        "appt_line": "- **{doctor}**, {date}, {time} · {hospital} ({status})",
        "orders_login": "अपने पेशेंट अकाउंट से लॉग इन करें, फिर मैं आपके ऑर्डर ट्रैक करूँगी।",
        "orders_none": "आपने अभी तक कोई दवा ऑर्डर नहीं की है।",
        "orders_header": "आपके हाल के ऑर्डर:",
        "order_line": "- ऑर्डर **#{id}** · {items} आइटम · ₹{total} · **{status}**",
        "child_note": "बच्चों के लिए दवा की मात्रा उम्र और वज़न पर निर्भर करती है, इसलिए मैं यहाँ दवा नहीं सुझाऊँगी। **बच्चों के डॉक्टर (पीडियाट्रिशियन) को दिखाएं।**",
        "pregnancy_note": "गर्भावस्था या स्तनपान के दौरान डॉक्टर की सलाह के बिना कोई दवा न लें। **स्त्री रोग विशेषज्ञ (गायनेकोलॉजिस्ट) को दिखाएं।**",
        "otc_intro": "{labels} के लिए हमारी फ़ार्मेसी की ये बिना पर्ची वाली दवाइयाँ मदद कर सकती हैं:",
        "and": " और ",
        "tip": "💡 {advice} डॉक्टर को दिखाएं अगर {see_doctor}।",
        "if_not_improve": "आराम न मिले तो **{title}** को दिखाएं। सबसे अच्छी रेटिंग वाले{where}:",
        "right_doctor": "इसके लिए **{title}** सही डॉक्टर हैं। सबसे अच्छी रेटिंग वाले{where}:",
        "where": " ({city})",
        "all_doctors": "सभी {title}",
        "syrup_diabetes": "आपको डायबिटीज़ है — शुगर-फ़्री सिरप लें; फ़ार्मासिस्ट से पूछें।",
        "skipped_allergy": "मैंने **{name}** नहीं सुझाई क्योंकि आपकी प्रोफ़ाइल में {word} से एलर्जी लिखी है।",
        "skipped_condition": "मैंने **{name}** नहीं सुझाई क्योंकि {reason} में इसकी सलाह नहीं दी जाती।",
        "skipped_pregnancy": "मैंने **{name}** नहीं सुझाई क्योंकि गर्भावस्था में इसकी सलाह नहीं दी जाती।",
        "hello": "नमस्ते{name}! मैं {assistant} हूँ, आपकी MediBook सहायक। ",
        "capabilities": "मैं आपकी मदद कर सकती हूँ:\n- लक्षणों के हिसाब से सही डॉक्टर ढूँढने में\n- आम बिना पर्ची वाली दवाइयाँ सुझाने में\n- आपकी पर्ची की दवाइयाँ कार्ट में जोड़ने में\n- आपके ऑर्डर और अपॉइंटमेंट ट्रैक करने में",
        "fallback": "माफ़ कीजिए, मैं समझ नहीं पाई। अपने लक्षण बताएं (जैसे *“एक हफ़्ते से घुटने में दर्द”*), बुकिंग, पेमेंट या ऑर्डर के बारे में पूछें, या 📎 से पर्ची जोड़ें।",
        "footer": "पैक पर लिखे निर्देश या फ़ार्मासिस्ट की सलाह के अनुसार ही लें। यह सामान्य जानकारी है, निदान नहीं। 3 दिन से ज़्यादा तकलीफ़ रहे, बढ़ जाए या आप पक्के न हों तो डॉक्टर को दिखाएं।",
        "image_basic": "बेसिक मोड में मैं यह फ़ोटो नहीं पढ़ पाई। कृपया पर्ची से दवाइयों के नाम लिखें, या **मेरी पिछली पर्ची से दवाइयाँ जोड़ें** दबाएं।",
        "disclaimer": "सिरी सामान्य जानकारी देती है, निदान नहीं। इमरजेंसी में 112 पर कॉल करें।",
        "quick_default": ["घुटने के दर्द के लिए कौन सा डॉक्टर?", "मुझे बुखार और सिर दर्द है", "मेरी पिछली पर्ची से दवाइयाँ जोड़ें", "मेरा ऑर्डर कहाँ है?"],
        "quick_after": ["अपॉइंटमेंट कैसे बुक करें?", "मेरी पिछली पर्ची से दवाइयाँ जोड़ें"],
        "quick_find": ["बुखार के लिए कौन सा डॉक्टर?"],
        "reasons": {"kidney_disease": "किडनी की बीमारी", "heart_disease": "दिल की बीमारी", "hypertension": "हाई ब्लड प्रेशर", "asthma": "अस्थमा"},
        "status": {"placed": "ऑर्डर हो गया", "shipped": "रास्ते में", "delivered": "डिलीवर हो गया", "cancelled": "रद्द", "confirmed": "कन्फ़र्म", "pending_payment": "पेमेंट बाकी"},
        "links": {
            "Find a doctor": "डॉक्टर खोजें", "My appointments": "मेरी अपॉइंटमेंट", "My orders": "मेरे ऑर्डर", "Pharmacy": "फ़ार्मेसी",
            "Open health profile": "हेल्थ प्रोफ़ाइल खोलें", "My dashboard": "मेरा डैशबोर्ड", "Log in": "लॉग इन करें", "Track orders": "ऑर्डर ट्रैक करें",
        },
    },
    "te": {
        "self_harm": "మీరు ఇలా బాధపడుతున్నందుకు నాకు చాలా బాధగా ఉంది. మీరు ఒంటరిగా లేరు. దయచేసి ఇప్పుడే ఎవరితోనైనా మాట్లాడండి: **{mental}** కి కాల్ చేయండి, లేదా వెంటనే ప్రమాదంలో ఉంటే **112** కి కాల్ చేయండి. వీలైతే మీరు నమ్మే వ్యక్తికి మీ భావాలు చెప్పండి.",
        "emergency": "⚠️ ఇది మెడికల్ ఎమర్జెన్సీ కావచ్చు. వెంటనే **112** కి లేదా అంబులెన్స్ కోసం **108** కి కాల్ చేయండి, లేదా దగ్గరలోని ఎమర్జెన్సీ విభాగానికి వెళ్లండి. అపాయింట్మెంట్ కోసం ఎదురుచూడకండి.",
        "er_hospital": "{name} (24x7 ఎమర్జెన్సీ) · {phone}",
        "login_for_rx": "దయచేసి మీ పేషెంట్ అకౌంట్‌తో లాగిన్ అవ్వండి, తర్వాత నేను మీ ప్రిస్క్రిప్షన్ చదువుతాను.",
        "no_rx": "MediBook కన్సల్టేషన్ నుండి ఇంకా ఏ ప్రిస్క్రిప్షన్ కనిపించలేదు. మీ ప్రిస్క్రిప్షన్ ఫోటో జత చేయడానికి 📎 బటన్ నొక్కండి, లేదా మందుల పేర్లు ఇక్కడ టైప్ చేయండి.",
        "origin_attached": "మీరు పంపిన ప్రిస్క్రిప్షన్",
        "origin_last": "{doctor} ఇచ్చిన ప్రిస్క్రిప్షన్ ({date})",
        "rx_no_match": "నేను {origin} చదివాను, కానీ మా ఫార్మసీలో ఏ మందూ సరిపోలలేదు. ఫోటో అయితే స్పష్టమైన, వెలుతురు ఉన్న ఫోటో పంపండి, లేదా మందుల పేర్లు టైప్ చేయండి.",
        "rx_saw": "నాకు కనిపించినవి: {items}",
        "rx_found_one": "{origin}లో నాకు **1 మందు** దొరికింది. జాబితా చూసి, పరిమాణం మార్చి **కార్ట్‌కు జోడించు** నొక్కండి.",
        "rx_found_many": "{origin}లో నాకు **{n} మందులు** దొరికాయి. జాబితా చూసి, పరిమాణం మార్చి **కార్ట్‌కు జోడించు** నొక్కండి.",
        "rx_note": " Rx గుర్తు ఉన్న మందులకు డెలివరీ సమయంలో అసలు ప్రిస్క్రిప్షన్ చూపించాలి.",
        "rx_missing": "మా స్టోర్‌లో అందుబాటులో లేనివి: {items}.",
        "rx_login_link": "కార్ట్‌కు జోడించడానికి లాగిన్ అవ్వండి",
        "appts_login": "మీ పేషెంట్ అకౌంట్‌తో లాగిన్ అవ్వండి, తర్వాత మీ అపాయింట్మెంట్లు చూపిస్తాను.",
        "appts_none": "మీకు రాబోయే అపాయింట్మెంట్లు ఏవీ లేవు. డాక్టర్‌ను వెతకడంలో సహాయం చేయమంటారా?",
        "appts_header": "మీ రాబోయే అపాయింట్మెంట్లు:",
        "appt_line": "- **{doctor}**, {date}, {time} · {hospital} ({status})",
        "orders_login": "మీ పేషెంట్ అకౌంట్‌తో లాగిన్ అవ్వండి, తర్వాత మీ ఆర్డర్లు ట్రాక్ చేస్తాను.",
        "orders_none": "మీరు ఇంకా ఏ మందుల ఆర్డర్ చేయలేదు.",
        "orders_header": "మీ తాజా ఆర్డర్లు:",
        "order_line": "- ఆర్డర్ **#{id}** · {items} ఐటమ్స్ · ₹{total} · **{status}**",
        "child_note": "పిల్లలకు మందు మోతాదు వయస్సు, బరువుపై ఆధారపడుతుంది, అందుకే నేను ఇక్కడ మందులు సూచించను. **పిల్లల వైద్యుడిని (పీడియాట్రిషియన్) సంప్రదించండి.**",
        "pregnancy_note": "గర్భధారణ లేదా పాలిచ్చే సమయంలో డాక్టర్ సలహా లేకుండా ఏ మందూ వాడకండి. **గైనకాలజిస్ట్‌ను సంప్రదించండి.**",
        "otc_intro": "{labels} కోసం మా ఫార్మసీలోని ఈ ప్రిస్క్రిప్షన్ అవసరం లేని మందులు సహాయపడతాయి:",
        "and": " మరియు ",
        "tip": "💡 {advice} ఇలా ఉంటే డాక్టర్‌ను కలవండి: {see_doctor}.",
        "if_not_improve": "తగ్గకపోతే **{title}**ను సంప్రదించండి. మంచి రేటింగ్ ఉన్నవారు{where}:",
        "right_doctor": "దీనికి **{title}** సరైన డాక్టర్. మంచి రేటింగ్ ఉన్నవారు{where}:",
        "where": " ({city})",
        "all_doctors": "అందరు {title}",
        "syrup_diabetes": "మీకు షుగర్ ఉంది — షుగర్-ఫ్రీ సిరప్ ఎంచుకోండి; ఫార్మసిస్ట్‌ను అడగండి.",
        "skipped_allergy": "మీ ప్రొఫైల్‌లో {word} అలర్జీ ఉన్నందున నేను **{name}** సూచించలేదు.",
        "skipped_condition": "{reason} ఉన్నవారికి సిఫార్సు చేయనందున నేను **{name}** సూచించలేదు.",
        "skipped_pregnancy": "గర్భధారణలో సిఫార్సు చేయనందున నేను **{name}** సూచించలేదు.",
        "hello": "నమస్కారం{name}! నేను {assistant}, మీ MediBook సహాయకురాలిని. ",
        "capabilities": "నేను మీకు సహాయం చేయగలను:\n- మీ లక్షణాలకు సరైన డాక్టర్‌ను కనుగొనడంలో\n- సాధారణ ప్రిస్క్రిప్షన్ అవసరం లేని మందులు సూచించడంలో\n- మీ ప్రిస్క్రిప్షన్ మందులను కార్ట్‌కు జోడించడంలో\n- మీ ఆర్డర్లు, అపాయింట్మెంట్లు ట్రాక్ చేయడంలో",
        "fallback": "క్షమించండి, నాకు అర్థం కాలేదు. మీ లక్షణాలు చెప్పండి (ఉదా. *“వారం రోజులుగా మోకాలు నొప్పి”*), బుకింగ్, పేమెంట్ లేదా ఆర్డర్ల గురించి అడగండి, లేదా 📎 తో ప్రిస్క్రిప్షన్ జత చేయండి.",
        "footer": "ప్యాక్‌పై ఉన్న సూచనల ప్రకారం లేదా ఫార్మసిస్ట్ సలహాతో మాత్రమే వాడండి. ఇది సాధారణ సమాచారం, రోగ నిర్ధారణ కాదు. 3 రోజులకు మించి ఉన్నా, ఎక్కువైనా, సందేహం ఉన్నా డాక్టర్‌ను కలవండి.",
        "image_basic": "బేసిక్ మోడ్‌లో ఈ ఫోటో చదవలేకపోయాను. దయచేసి ప్రిస్క్రిప్షన్‌లోని మందుల పేర్లు టైప్ చేయండి, లేదా **నా చివరి ప్రిస్క్రిప్షన్ మందులు జోడించు** నొక్కండి.",
        "disclaimer": "సిరి సాధారణ సమాచారం మాత్రమే ఇస్తుంది, రోగ నిర్ధారణ కాదు. ఎమర్జెన్సీలో 112 కి కాల్ చేయండి.",
        "quick_default": ["మోకాలు నొప్పికి ఏ డాక్టర్?", "నాకు జ్వరం, తలనొప్పి ఉన్నాయి", "నా చివరి ప్రిస్క్రిప్షన్ మందులు జోడించు", "నా ఆర్డర్ ఎక్కడ ఉంది?"],
        "quick_after": ["అపాయింట్మెంట్ ఎలా బుక్ చేయాలి?", "నా చివరి ప్రిస్క్రిప్షన్ మందులు జోడించు"],
        "quick_find": ["జ్వరానికి ఏ డాక్టర్?"],
        "reasons": {"kidney_disease": "కిడ్నీ వ్యాధి", "heart_disease": "గుండె జబ్బు", "hypertension": "హై బీపీ", "asthma": "ఆస్తమా"},
        "status": {"placed": "ఆర్డర్ అయింది", "shipped": "దారిలో ఉంది", "delivered": "డెలివర్ అయింది", "cancelled": "రద్దు అయింది", "confirmed": "కన్ఫర్మ్", "pending_payment": "పేమెంట్ పెండింగ్"},
        "links": {
            "Find a doctor": "డాక్టర్‌ను వెతకండి", "My appointments": "నా అపాయింట్మెంట్లు", "My orders": "నా ఆర్డర్లు", "Pharmacy": "ఫార్మసీ",
            "Open health profile": "హెల్త్ ప్రొఫైల్ తెరవండి", "My dashboard": "నా డాష్‌బోర్డ్", "Log in": "లాగిన్", "Track orders": "ఆర్డర్లు ట్రాక్ చేయండి",
        },
    },
}

SPECIALIST_TITLE = {
    "hi": {
        "General Physician": "जनरल फ़िज़िशियन", "Cardiology": "हृदय रोग विशेषज्ञ (कार्डियोलॉजिस्ट)",
        "Dermatology": "त्वचा रोग विशेषज्ञ (डर्मेटोलॉजिस्ट)", "Orthopedics": "हड्डी रोग विशेषज्ञ (ऑर्थोपेडिक)",
        "Pediatrics": "बच्चों के डॉक्टर (पीडियाट्रिशियन)", "Gynecology": "स्त्री रोग विशेषज्ञ (गायनेकोलॉजिस्ट)",
        "Neurology": "न्यूरोलॉजिस्ट", "ENT": "नाक-कान-गला विशेषज्ञ (ENT)", "Ophthalmology": "आँखों के डॉक्टर",
        "Dentistry": "दांतों के डॉक्टर (डेंटिस्ट)",
    },
    "te": {
        "General Physician": "జనరల్ ఫిజీషియన్", "Cardiology": "గుండె వైద్యుడు (కార్డియాలజిస్ట్)",
        "Dermatology": "చర్మ వైద్యుడు (డెర్మటాలజిస్ట్)", "Orthopedics": "ఎముకల వైద్యుడు (ఆర్థోపెడిక్)",
        "Pediatrics": "పిల్లల వైద్యుడు (పీడియాట్రిషియన్)", "Gynecology": "గైనకాలజిస్ట్",
        "Neurology": "న్యూరాలజిస్ట్", "ENT": "ముక్కు-చెవి-గొంతు నిపుణులు (ENT)", "Ophthalmology": "కంటి వైద్యుడు",
        "Dentistry": "దంత వైద్యుడు (డెంటిస్ట్)",
    },
}

# label / advice / see_doctor for each OTC rule key in knowledge.OTC_RULES
OTC_TEXT = {
    "hi": {
        "fever": ("बुखार", "आराम करें, खूब पानी पिएं और हर कुछ घंटे में तापमान जांचें।", "बुखार 103°F (39.4°C) से ऊपर हो, 3 दिन से ज़्यादा रहे, दाने, गर्दन में अकड़न या घबराहट हो"),
        "headache": ("सिर दर्द", "शांत, अंधेरे कमरे में आराम करें और पानी पिएं। स्क्रीन से ब्रेक लेने से तनाव वाला सिर दर्द कम होता है।", "अचानक बहुत तेज़ सिर दर्द हो, चोट के बाद दर्द हो, या साथ में धुंधला दिखे या उल्टी हो"),
        "body_pain": ("बदन या मांसपेशियों का दर्द", "उस हिस्से को आराम दें, पहले दिन ठंडी और उसके बाद गर्म सिकाई करें।", "सूजन हो, जोड़ हिला न सकें, सुन्नपन हो, या गिरने के बाद दर्द हो"),
        "cold": ("जुकाम या एलर्जी", "भाप लेने और गर्म पानी पीने से नाक खुलती है। सेटिरिज़िन से नींद आ सकती है।", "एक हफ़्ते से ज़्यादा तकलीफ़ रहे, तेज़ बुखार हो, या सांस में घरघराहट हो"),
        "cough": ("खांसी", "गुनगुने पानी में शहद (बड़ों के लिए) और भाप लेने से गले को आराम मिलता है।", "2 हफ़्ते से ज़्यादा खांसी रहे, बलगम में खून आए, या सांस फूले"),
        "congestion": ("बंद नाक", "दिन में 2–3 बार भाप लेने से नाक खुलती है।", "चेहरे में दर्द के साथ बुखार हो या 10 दिन से ज़्यादा तकलीफ़ रहे"),
        "acidity": ("एसिडिटी", "थोड़ा-थोड़ा खाएं, रात को देर से मसालेदार खाना न खाएं, और खाने के तुरंत बाद न लेटें।", "दर्द बांह या जबड़े तक जाए, काला मल आए, निगलने में दिक्कत हो या वज़न घटे"),
        "diarrhoea": ("दस्त या पानी की कमी", "पानी और नमक की कमी पूरी करने के लिए थोड़ा-थोड़ा ORS पीते रहें। चावल और दही जैसा हल्का खाना खाएं।", "मल में खून आए, तेज़ बुखार हो, 8 घंटे पेशाब न आए, या 2 दिन से ज़्यादा तकलीफ़ रहे"),
        "itch": ("खुजली या दाने", "उस जगह को साफ़ और सूखा रखें और खुजलाएं नहीं।", "दाने फैलें, साथ में बुखार हो, या चेहरे-होंठों पर सूजन हो"),
        "dry_skin": ("रूखी त्वचा", "नहाने के तुरंत बाद मॉइस्चराइज़र लगाएं और गुनगुने (गर्म नहीं) पानी से नहाएं।", "त्वचा फटे, खून आए या इन्फ़ेक्शन हो"),
        "wound": ("छोटी चोट या कट", "साफ़ पानी से धोएं, पतला किया हुआ एंटीसेप्टिक लगाएं और पट्टी करें।", "गहरा या खुला घाव हो, जानवर ने काटा हो, जंग लगी चीज़ से चोट हो (टिटनेस का इंजेक्शन लग सकता है) या इन्फ़ेक्शन के लक्षण हों"),
        "immunity": ("कमज़ोरी या थकान", "सप्लीमेंट से ज़्यादा ज़रूरी है संतुलित खाना, अच्छी नींद और धूप।", "हफ़्तों तक थकान रहे, सांस फूले या वज़न घटे; ब्लड टेस्ट की ज़रूरत हो सकती है"),
    },
    "te": {
        "fever": ("జ్వరం", "విశ్రాంతి తీసుకోండి, ఎక్కువగా నీళ్లు తాగండి, కొన్ని గంటలకోసారి టెంపరేచర్ చూసుకోండి.", "జ్వరం 103°F (39.4°C) దాటితే, 3 రోజులకు మించి ఉంటే, దద్దుర్లు, మెడ బిగుసుకుపోవడం లేదా అయోమయం ఉంటే"),
        "headache": ("తలనొప్పి", "నిశ్శబ్దంగా, చీకటిగా ఉన్న గదిలో విశ్రాంతి తీసుకుని నీళ్లు తాగండి. స్క్రీన్ నుండి విరామం తీసుకుంటే టెన్షన్ తలనొప్పి తగ్గుతుంది.", "అకస్మాత్తుగా తీవ్రమైన తలనొప్పి, దెబ్బ తగిలిన తర్వాత నొప్పి, లేదా చూపు మసకబారడం, వాంతులు ఉంటే"),
        "body_pain": ("ఒళ్ళు లేదా కండరాల నొప్పులు", "ఆ భాగానికి విశ్రాంతి ఇవ్వండి, మొదటి రోజు చల్లని కాపడం, తర్వాత వేడి కాపడం పెట్టండి.", "వాపు ఉంటే, కీలు కదపలేకపోతే, తిమ్మిరి ఉంటే, లేదా పడిపోయిన తర్వాత నొప్పి ఉంటే"),
        "cold": ("జలుబు లేదా అలర్జీ", "ఆవిరి పట్టడం, వేడి ద్రవాలు తాగడం వల్ల ముక్కు దిబ్బడ తగ్గుతుంది. సెటిరిజిన్ వల్ల నిద్ర రావచ్చు.", "వారం కంటే ఎక్కువ ఉంటే, తీవ్ర జ్వరం ఉంటే, లేదా ఊపిరిలో పిల్లికూతలు ఉంటే"),
        "cough": ("దగ్గు", "గోరువెచ్చని నీటిలో తేనె (పెద్దలకు), ఆవిరి పట్టడం గొంతుకు ఉపశమనం ఇస్తాయి.", "2 వారాలకు మించి దగ్గు ఉంటే, కఫంలో రక్తం వస్తే, లేదా ఆయాసం ఉంటే"),
        "congestion": ("ముక్కు దిబ్బడ", "రోజుకు 2–3 సార్లు ఆవిరి పట్టడం వల్ల ముక్కు దిబ్బడ తగ్గుతుంది.", "జ్వరంతో పాటు ముఖంలో నొప్పి ఉంటే లేదా 10 రోజులకు మించి ఉంటే"),
        "acidity": ("ఎసిడిటీ", "కొంచెం కొంచెం తినండి, రాత్రి ఆలస్యంగా కారంగా తినకండి, తిన్న వెంటనే పడుకోకండి.", "నొప్పి చేయి లేదా దవడ వరకు పాకితే, మలం నల్లగా ఉంటే, మింగడం కష్టంగా ఉంటే లేదా బరువు తగ్గితే"),
        "diarrhoea": ("విరేచనాలు లేదా డీహైడ్రేషన్", "కోల్పోయిన నీరు, లవణాలు తిరిగి పొందడానికి ORS తరచుగా తాగుతూ ఉండండి. అన్నం, పెరుగు వంటి తేలికైన ఆహారం తినండి.", "మలంలో రక్తం ఉంటే, తీవ్ర జ్వరం ఉంటే, 8 గంటలు మూత్రం రాకపోతే, లేదా 2 రోజులకు మించి ఉంటే"),
        "itch": ("దురద లేదా దద్దుర్లు", "ఆ ప్రాంతాన్ని శుభ్రంగా, పొడిగా ఉంచండి, గోకకండి.", "దద్దుర్లు వ్యాపిస్తుంటే, జ్వరం కూడా ఉంటే, లేదా ముఖం, పెదవులు వాస్తే"),
        "dry_skin": ("పొడి చర్మం", "స్నానం చేసిన వెంటనే మాయిశ్చరైజర్ రాయండి, గోరువెచ్చని (వేడి కాదు) నీటితో స్నానం చేయండి.", "చర్మం పగిలి రక్తం వస్తుంటే లేదా ఇన్ఫెక్షన్ ఉంటే"),
        "wound": ("చిన్న గాయాలు", "శుభ్రమైన నీటితో కడిగి, పలుచన చేసిన యాంటీసెప్టిక్ రాసి, బ్యాండేజ్ వేయండి.", "లోతైన లేదా తెరుచుకున్న గాయం, జంతువు కాటు, తుప్పు పట్టిన వస్తువుతో గాయం (టెటనస్ ఇంజెక్షన్ అవసరం కావచ్చు) లేదా ఇన్ఫెక్షన్ లక్షణాలు ఉంటే"),
        "immunity": ("నీరసం లేదా అలసట", "సప్లిమెంట్ల కంటే సమతుల్య ఆహారం, నిద్ర, ఎండ ముఖ్యం.", "వారాల తరబడి అలసట ఉంటే, ఆయాసం ఉంటే లేదా బరువు తగ్గితే; రక్త పరీక్ష అవసరం కావచ్చు"),
    },
}

# Answers for knowledge.FAQ, in the same order
FAQ_TEXT = {
    "hi": [
        "बुकिंग में एक मिनट से भी कम लगता है:\n- **डॉक्टर** खोलें और डॉक्टर चुनें\n- तारीख और खाली समय चुनें\n- **Book & pay** दबाकर पेमेंट पूरा करें\nफिर आपकी अपॉइंटमेंट **मेरी अपॉइंटमेंट** में दिखेगी।",
        "**मेरी अपॉइंटमेंट** (या **मेरे ऑर्डर**) खोलें, **Cancel** दबाएं और पक्का करने के लिए फिर से दबाएं। चुकाई गई रकम अपने-आप उसी पेमेंट तरीके में वापस आ जाती है। समय बदलने के लिए रद्द करके नया स्लॉट बुक करें।",
        "पेड बुकिंग या ऑर्डर रद्द करने पर रिफंड अपने-आप होता है। ऑनलाइन पेमेंट उसी UPI/कार्ड/बैंक खाते में वापस जाता है। बैंक में दिखने में आमतौर पर 5–7 कामकाजी दिन लगते हैं।",
        "हम Razorpay के सुरक्षित चेकआउट से UPI, डेबिट/क्रेडिट कार्ड, नेट बैंकिंग और वॉलेट लेते हैं, और दवा ऑर्डर पर कैश ऑन डिलीवरी भी। पेमेंट फ़ेल हो जाए तो बुकिंग या ऑर्डर खोलकर **Pay now** दबाएं — आपसे दो बार पैसे नहीं कटेंगे।",
        "₹499 से ज़्यादा के दवा ऑर्डर पर **डिलीवरी मुफ़्त** है, वरना ₹40। हर ऑर्डर को **मेरे ऑर्डर** में ऑर्डर हुआ → रास्ते में → डिलीवर हुआ तक ट्रैक कर सकते हैं।",
        "आपकी **हेल्थ प्रोफ़ाइल** में आपकी बीमारियाँ (जैसे डायबिटीज़ या थायराइड), एलर्जी, दवाइयाँ और इमरजेंसी कॉन्टैक्ट रहते हैं। डॉक्टर कंसल्टेशन से पहले इसे देखते हैं, और दवा सुझाते समय मैं भी इसी से सुरक्षा जांचती हूँ।",
        "कंसल्टेशन पूरा होने के बाद आपके डैशबोर्ड और **मेरी अपॉइंटमेंट** में **Rate visit** बटन आता है। आपकी रेटिंग से डॉक्टर की रेटिंग अपडेट होती है।",
        "अभी पासवर्ड रीसेट MediBook टीम करती है। अपने यूज़रनेम और रजिस्टर्ड ईमेल के साथ सपोर्ट से संपर्क करें।",
        "दवा ऑर्डर पर कैश ऑन डिलीवरी मिलता है। पेमेंट स्क्रीन पर इसे चुनें और ऑर्डर आने पर डिलीवरी पार्टनर को पैसे दें।",
        "MediBook सपोर्ट से support@medibook.local पर संपर्क करें। मेडिकल इमरजेंसी में हमेशा 112 (या एम्बुलेंस के लिए 108) पर कॉल करें।",
    ],
    "te": [
        "బుకింగ్‌కు ఒక నిమిషం కూడా పట్టదు:\n- **డాక్టర్లు** తెరిచి డాక్టర్‌ను ఎంచుకోండి\n- తేదీ, ఖాళీ సమయం ఎంచుకోండి\n- **Book & pay** నొక్కి పేమెంట్ పూర్తి చేయండి\nతర్వాత మీ అపాయింట్మెంట్ **నా అపాయింట్మెంట్లు**లో కనిపిస్తుంది.",
        "**నా అపాయింట్మెంట్లు** (లేదా **నా ఆర్డర్లు**) తెరిచి **Cancel** నొక్కండి, నిర్ధారించడానికి మళ్లీ నొక్కండి. చెల్లించిన మొత్తం అదే పేమెంట్ పద్ధతికి ఆటోమేటిక్‌గా రీఫండ్ అవుతుంది. సమయం మార్చాలంటే రద్దు చేసి కొత్త స్లాట్ బుక్ చేయండి.",
        "చెల్లించిన బుకింగ్ లేదా ఆర్డర్ రద్దు చేస్తే రీఫండ్ ఆటోమేటిక్‌గా జరుగుతుంది. ఆన్‌లైన్ పేమెంట్ అదే UPI/కార్డ్/బ్యాంక్ ఖాతాకు తిరిగి వెళ్తుంది. బ్యాంక్‌లో కనిపించడానికి సాధారణంగా 5–7 పని దినాలు పడుతుంది.",
        "Razorpay సురక్షిత చెక్‌అవుట్ ద్వారా UPI, డెబిట్/క్రెడిట్ కార్డ్, నెట్ బ్యాంకింగ్, వాలెట్లు అంగీకరిస్తాం; మందుల ఆర్డర్లకు క్యాష్ ఆన్ డెలివరీ కూడా ఉంది. పేమెంట్ విఫలమైతే బుకింగ్ లేదా ఆర్డర్ తెరిచి **Pay now** నొక్కండి — రెండుసార్లు డబ్బు కట్ అవ్వదు.",
        "₹499 కంటే ఎక్కువ మందుల ఆర్డర్లకు **డెలివరీ ఉచితం**, లేకపోతే ₹40. ప్రతి ఆర్డర్‌ను **నా ఆర్డర్లు**లో ఆర్డర్ అయింది → దారిలో ఉంది → డెలివర్ అయింది వరకు ట్రాక్ చేయవచ్చు.",
        "మీ **హెల్త్ ప్రొఫైల్**లో మీ వ్యాధులు (షుగర్, థైరాయిడ్ వంటివి), అలర్జీలు, మందులు, ఎమర్జెన్సీ కాంటాక్ట్ ఉంటాయి. కన్సల్టేషన్‌కు ముందు డాక్టర్లు దీన్ని చూస్తారు, మందులు సూచించేటప్పుడు నేను కూడా దీనితో భద్రత తనిఖీ చేస్తాను.",
        "కన్సల్టేషన్ పూర్తయిన తర్వాత మీ డాష్‌బోర్డ్‌లో, **నా అపాయింట్మెంట్లు**లో **Rate visit** బటన్ వస్తుంది. మీ రేటింగ్‌తో డాక్టర్ రేటింగ్ అప్‌డేట్ అవుతుంది.",
        "ప్రస్తుతం పాస్‌వర్డ్ రీసెట్ MediBook టీమ్ చేస్తుంది. మీ యూజర్‌నేమ్, రిజిస్టర్డ్ ఈమెయిల్‌తో సపోర్ట్‌ను సంప్రదించండి.",
        "మందుల ఆర్డర్లకు క్యాష్ ఆన్ డెలివరీ ఉంది. పేమెంట్ స్క్రీన్‌లో దాన్ని ఎంచుకుని, ఆర్డర్ వచ్చినప్పుడు డెలివరీ పార్ట్‌నర్‌కు డబ్బు ఇవ్వండి.",
        "MediBook సపోర్ట్‌ను support@medibook.local లో సంప్రదించండి. మెడికల్ ఎమర్జెన్సీలో ఎప్పుడూ 112 (లేదా అంబులెన్స్ కోసం 108) కి కాల్ చేయండి.",
    ],
}


def S(lang):
    return STRINGS.get(lang, STRINGS["en"])


def link_label(lang, label):
    return S(lang)["links"].get(label, label)


def specialist_title(lang, specialty, default):
    return SPECIALIST_TITLE.get(lang, {}).get(specialty, default)


def otc_text(lang, rule):
    """(label, advice, see_doctor) for an OTC rule in the given language."""
    if lang in OTC_TEXT and rule["key"] in OTC_TEXT[lang]:
        return OTC_TEXT[lang][rule["key"]]
    return rule["label"], rule["advice"], rule["see_doctor"]


def faq_text(lang, index, default):
    if lang in FAQ_TEXT and index < len(FAQ_TEXT[lang]):
        return FAQ_TEXT[lang][index]
    return default
