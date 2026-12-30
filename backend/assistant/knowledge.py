"""
Siri's built-in knowledge. Plain data so it is easy to review and extend.

Medical safety rules (also enforced in code):
  * Only OVER-THE-COUNTER items from our own catalogue are ever suggested.
  * Suggestions are filtered against the patient's allergies and conditions.
  * Children and pregnancy -> no medicine suggestions, see a doctor.
  * Danger signs -> emergency message first, nothing else.
"""

ASSISTANT_NAME = "Siri"

EMERGENCY_NUMBER = "112"
AMBULANCE_NUMBER = "108"
MENTAL_HEALTH_LINE = "Tele-MANAS 14416 (free, 24x7)"

# Danger signs -> stop and send to emergency care
RED_FLAGS = [
    "chest pain", "chest tightness", "heart attack", "can't breathe", "cant breathe", "cannot breathe",
    "difficulty breathing", "shortness of breath", "struggling to breathe", "unconscious", "fainted",
    "passed out", "stroke", "face drooping", "slurred speech", "one side weak", "severe bleeding",
    "bleeding heavily", "won't stop bleeding", "seizure", "having fits", "poisoning", "swallowed poison",
    "overdose", "severe burn", "coughing blood", "vomiting blood", "blue lips",
]
SELF_HARM = ["suicide", "suicidal", "kill myself", "end my life", "self harm", "self-harm", "hurt myself", "want to die"]

# Symptom keywords -> the right specialist (names match the Specialty table)
SYMPTOM_SPECIALTY = [
    ("General Physician", ["fever", "cold", "cough", "flu", "body ache", "body pain", "weakness", "tired", "fatigue",
                           "infection", "typhoid", "dengue", "malaria", "vomit", "diarrh", "loose motion", "stomach",
                           "acidity", "gas", "indigestion", "diabetes", "sugar", "thyroid", "checkup", "check-up",
                           "general", "weight loss", "jaundice"]),
    ("Cardiology", ["heart", "palpitation", "blood pressure", "bp", "hypertension", "cholesterol", "chest discomfort",
                    "breathless on walking", "swollen feet"]),
    ("Dermatology", ["skin", "rash", "acne", "pimple", "itch", "eczema", "psoriasis", "hair fall", "hairfall",
                     "dandruff", "fungal", "allergy on skin", "pigmentation", "nail"]),
    ("Orthopedics", ["joint", "knee", "back pain", "backache", "fracture", "bone", "shoulder", "sprain", "neck pain",
                     "spine", "ligament", "sports injury", "arthritis", "hip pain", "ankle"]),
    ("Pediatrics", ["child", "baby", "kid", "infant", "toddler", "newborn", "my son", "my daughter", "vaccination"]),
    ("Gynecology", ["period", "menstrua", "pregnan", "pcos", "pcod", "white discharge", "fertility", "menopause",
                    "irregular cycle"]),
    ("Neurology", ["headache", "migraine", "seizure", "epilep", "numb", "tingling", "dizz", "vertigo", "memory",
                   "paralysis", "tremor", "nerve"]),
    ("ENT", ["ear", "nose", "throat", "sinus", "tonsil", "hearing", "sore throat", "nosebleed", "snoring", "voice"]),
    ("Ophthalmology", ["eye", "vision", "blurry", "blurred", "red eye", "spectacles", "cataract", "watering eye", "squint"]),
    ("Dentistry", ["tooth", "teeth", "gum", "dental", "cavity", "toothache", "braces", "mouth ulcer", "wisdom"]),
]

# How to name the doctor in a sentence
SPECIALIST_TITLE = {
    "General Physician": "General Physician",
    "Cardiology": "Cardiologist",
    "Dermatology": "Dermatologist",
    "Orthopedics": "Orthopaedic specialist",
    "Pediatrics": "Paediatrician",
    "Gynecology": "Gynaecologist",
    "Neurology": "Neurologist",
    "ENT": "ENT specialist",
    "Ophthalmology": "Eye specialist",
    "Dentistry": "Dentist",
}

# Common minor problems -> OTC items from our catalogue (exact Medicine.name values)
OTC_RULES = [
    {
        "key": "fever", "label": "fever", "keywords": ["fever", "temperature", "feverish"],
        "medicines": ["Paracetamol 650 mg Tablet", "Digital Thermometer", "ORS Orange Sachet"],
        "advice": "Rest, drink plenty of fluids and check your temperature every few hours.",
        "see_doctor": "fever above 103°F (39.4°C), lasting more than 3 days, a rash, stiff neck or confusion",
    },
    {
        "key": "headache", "label": "headache", "keywords": ["headache", "head ache", "head pain"],
        "medicines": ["Paracetamol 650 mg Tablet"],
        "advice": "Rest in a quiet, dark room and drink water. Screen breaks help with tension headaches.",
        "see_doctor": "a sudden severe headache, headache after an injury, or with vision changes or vomiting",
    },
    {
        "key": "body_pain", "label": "muscle or body pain",
        "keywords": ["body pain", "body ache", "muscle pain", "sprain", "back pain", "backache", "joint pain", "neck pain", "cramp"],
        "medicines": ["Pain Relief Gel 30 g", "Ibuprofen 400 mg Tablet"],
        "advice": "Rest the area, use a cold pack for the first day and a warm pack after that.",
        "see_doctor": "swelling, inability to move the joint, numbness, or pain after a fall",
    },
    {
        "key": "cold", "label": "cold or allergy", "keywords": ["cold", "sneez", "runny nose", "allergy", "allergic", "watery eyes"],
        "medicines": ["Cetirizine 10 mg Tablet", "Steam Inhalation Capsules"],
        "advice": "Steam inhalation and warm fluids ease congestion. Cetirizine can cause drowsiness.",
        "see_doctor": "symptoms lasting over a week, high fever, or wheezing",
    },
    {
        "key": "cough", "label": "cough", "keywords": ["cough"],
        "medicines": ["Cough Syrup 100 ml", "Steam Inhalation Capsules"],
        "advice": "Warm water with honey (for adults) and steam can soothe the throat.",
        "see_doctor": "cough lasting more than 2 weeks, blood in sputum, or breathlessness",
    },
    {
        "key": "congestion", "label": "blocked nose", "keywords": ["blocked nose", "stuffy", "congestion", "sinus", "nose block"],
        "medicines": ["Steam Inhalation Capsules"],
        "advice": "Steam inhalation 2–3 times a day helps loosen congestion.",
        "see_doctor": "facial pain with fever or symptoms beyond 10 days",
    },
    {
        "key": "acidity", "label": "acidity", "keywords": ["acidity", "heartburn", "acid reflux", "gas", "indigestion", "bloating", "burning in stomach"],
        "medicines": ["Antacid Liquid 170 ml"],
        "advice": "Eat smaller meals, avoid spicy food late at night, and don't lie down right after eating.",
        "see_doctor": "pain that spreads to the arm or jaw, black stools, trouble swallowing, or weight loss",
    },
    {
        "key": "diarrhoea", "label": "loose motions or dehydration",
        "keywords": ["diarrh", "loose motion", "loose stool", "dehydrat", "vomiting", "vomit"],
        "medicines": ["ORS Orange Sachet"],
        "advice": "Sip ORS frequently to replace lost fluids and salts. Eat light food like rice and curd.",
        "see_doctor": "blood in stool, high fever, no urine for 8 hours, or symptoms beyond 2 days",
    },
    {
        "key": "itch", "label": "skin itching or rash", "keywords": ["itch", "rash", "insect bite", "sunburn", "prickly heat", "mosquito bite"],
        "medicines": ["Calamine Lotion 100 ml"],
        "advice": "Keep the area clean and dry and avoid scratching.",
        "see_doctor": "spreading rash, rash with fever, swelling of the face or lips",
    },
    {
        "key": "dry_skin", "label": "dry skin", "keywords": ["dry skin", "skin dryness", "cracked skin"],
        "medicines": ["Moisturising Cream 100 g"],
        "advice": "Moisturise right after a bath and use lukewarm (not hot) water.",
        "see_doctor": "cracked, bleeding or infected skin",
    },
    {
        "key": "wound", "label": "minor cuts", "keywords": ["cut", "wound", "scrape", "graze", "minor injury"],
        "medicines": ["Antiseptic Liquid 250 ml", "Adhesive Bandages"],
        "advice": "Wash with clean water, apply diluted antiseptic and cover with a bandage.",
        "see_doctor": "deep or gaping cuts, bites, rust injuries (you may need a tetanus shot) or signs of infection",
    },
    {
        "key": "immunity", "label": "low energy", "keywords": ["vitamin", "immunity", "low energy", "tiredness", "always tired"],
        "medicines": ["Multivitamin Tablets", "Vitamin C 500 mg Chewable"],
        "advice": "A balanced diet, sleep and sunlight matter more than supplements.",
        "see_doctor": "tiredness lasting weeks, breathlessness, or weight loss; a blood test may be needed",
    },
]

# Medicines to avoid for certain health-profile conditions (field name -> reason)
CAUTIONS = {
    "Ibuprofen 400 mg Tablet": {
        "kidney_disease": "kidney disease",
        "heart_disease": "heart disease",
        "hypertension": "high blood pressure",
        "asthma": "asthma",
    },
    "Cough Syrup 100 ml": {"diabetes": "diabetes (choose a sugar-free syrup; ask the pharmacist)"},
}
# Allergy words that also rule out a medicine
ALLERGY_GROUPS = {
    "Ibuprofen 400 mg Tablet": ["ibuprofen", "nsaid", "painkiller"],
    "Pain Relief Gel 30 g": ["diclofenac", "nsaid"],
    "Paracetamol 650 mg Tablet": ["paracetamol", "acetaminophen", "crocin", "dolo"],
    "Cetirizine 10 mg Tablet": ["cetirizine", "antihistamine"],
}

SAFETY_FOOTER = (
    "Use as directed on the pack or by your pharmacist. This is general guidance, not a diagnosis. "
    "See a doctor if symptoms last more than 3 days, get worse, or you're unsure."
)

CHILD_WORDS = ["child", "baby", "kid", "infant", "toddler", "newborn", "my son", "my daughter", "year old", "years old", "yr old"]
PREGNANCY_WORDS = ["pregnan", "breastfeed", "breast feed", "lactating"]

# Website help (FAQ). keywords -> answer + links
FAQ = [
    {
        "keywords": ["how to book", "how do i book", "book appointment", "book an appointment", "booking"],
        "answer": "Booking takes under a minute:\n- Open **Doctors** and pick a doctor\n- Choose a date and a free time slot\n- Tap **Book & pay** and complete the payment\nYour appointment then shows under **My appointments**.",
        "links": [{"label": "Find a doctor", "to": "/doctors"}],
    },
    {
        "keywords": ["cancel", "reschedule"],
        "answer": "Go to **My appointments** (or **My orders**), tap **Cancel**, then tap again to confirm. Paid amounts are refunded automatically to the original payment method. To reschedule, cancel and book a new slot.",
        "links": [{"label": "My appointments", "to": "/appointments"}, {"label": "My orders", "to": "/orders"}],
    },
    {
        "keywords": ["refund"],
        "answer": "Refunds are automatic when you cancel a paid booking or order. Online payments go back to the same UPI/card/bank account. Banks usually take 5–7 working days to show it.",
        "links": [{"label": "My appointments", "to": "/appointments"}],
    },
    {
        "keywords": ["payment", "pay ", "upi", "razorpay", "card", "net banking", "netbanking", "payment failed"],
        "answer": "We accept UPI, debit/credit cards, net banking and wallets through Razorpay's secure checkout, plus cash on delivery for medicine orders. If a payment failed, open the booking or order and tap **Pay now** to retry. You won't be charged twice.",
        "links": [{"label": "My orders", "to": "/orders"}],
    },
    {
        "keywords": ["delivery", "shipping", "delivery charge", "delivery fee", "free delivery"],
        "answer": "Medicine delivery is **free on orders above ₹499**, otherwise ₹40. You can follow every order from Placed → Shipped → Delivered under **My orders**.",
        "links": [{"label": "Pharmacy", "to": "/medicines"}],
    },
    {
        "keywords": ["health profile", "medical history", "my conditions", "update my details", "pre-existing"],
        "answer": "Your **Health profile** stores your conditions (like diabetes or thyroid), allergies, medicines and emergency contact. Doctors see it before your consultation, and I use it to keep medicine suggestions safe.",
        "links": [{"label": "Open health profile", "to": "/health-profile"}],
    },
    {
        "keywords": ["feedback", "review", "rate doctor", "rating"],
        "answer": "After your consultation is completed, a **Rate visit** button appears on your dashboard and under **My appointments**. Your ratings update the doctor's public rating.",
        "links": [{"label": "My dashboard", "to": "/dashboard"}],
    },
    {
        "keywords": ["password", "forgot", "login problem", "can't log in", "cant login"],
        "answer": "For now, password resets are handled by the MediBook team. Contact support with your username and registered email.",
        "links": [],
    },
    {
        "keywords": ["cash on delivery", "cod"],
        "answer": "Cash on delivery is available for medicine orders. Choose it on the payment screen and pay the delivery partner when your order arrives.",
        "links": [{"label": "Pharmacy", "to": "/medicines"}],
    },
    {
        "keywords": ["contact", "support", "customer care", "help desk"],
        "answer": "You can reach MediBook support at support@medibook.local. For medical emergencies always call 112 (or 108 for an ambulance).",
        "links": [],
    },
]

GREETINGS = ["hi", "hello", "hey", "hii", "namaste", "good morning", "good evening", "good afternoon", "siri"]

QUICK_REPLIES_DEFAULT = [
    "Which doctor should I see for knee pain?",
    "I have fever and headache",
    "Add medicines from my last prescription",
    "Where is my order?",
]
