"""
Siri's built-in (offline) engine. Deterministic, testable and safe:
works without any AI key. When an AI key is configured, llm.py uses the
same functions below as "tools", so both modes give consistent answers.

Languages: English, Hindi and Telugu (see i18n.py). The message is first "expanded"
with English meanings of Hindi/Telugu words, the English rules run, and the reply is
written with the templates of the patient's language.
"""
import re

from django.utils import timezone

from accounts.models import HealthProfile
from appointments.models import Appointment
from hospitals.models import Doctor, Hospital
from pharmacy.models import Medicine, Order

from . import i18n
from . import knowledge as K
from .prescription import match_prescription


# ------------------------------------------------------------------ helpers
def has(text, keyword):
    """Keyword match on word boundaries. Short words must match whole words ('ear' != 'year')."""
    kw = re.escape(keyword.lower())
    if len(keyword) <= 4 and " " not in keyword:
        return re.search(rf"\b{kw}(s|es)?\b", text) is not None
    return re.search(rf"\b{kw}", text) is not None


def any_of(text, words):
    return any(has(text, w) for w in words)


def new_response(reply="", lang="en"):
    return {"reply": reply, "cards": [], "prescription": None, "links": [], "quick_replies": [], "urgent": False, "lang": lang}


def health_of(user):
    if not user or getattr(user, "role", None) != "patient":
        return None
    try:
        return user.health_profile
    except HealthProfile.DoesNotExist:
        return None


def user_city(user, text=""):
    cities = list(Hospital.objects.values_list("city", flat=True).distinct())
    for city in cities:
        if has(text, city.lower()):
            return city
    if user and getattr(user, "address", ""):
        for city in cities:
            if city.lower() in user.address.lower():
                return city
    return None


def is_emergency(text):
    expanded = i18n.expand(text)
    return any_of(expanded, K.SELF_HARM) or any_of(expanded, K.RED_FLAGS)


# ------------------------------------------------------------------ tools (also used by the AI mode)
def detect_specialties(text):
    scores = []
    for order, (specialty, words) in enumerate(K.SYMPTOM_SPECIALTY):
        hits = sum(1 for w in words if has(text, w))
        if hits:
            scores.append((-hits, order, specialty))  # most hits first; ties -> earlier (more general) specialty
    scores.sort()
    return [s for _, _, s in scores[:2]]


def find_doctors(specialty, city=None, limit=3):
    qs = Doctor.objects.select_related("specialty", "hospital").filter(specialty__name__iexact=specialty)
    if city and qs.filter(hospital__city__iexact=city).exists():
        qs = qs.filter(hospital__city__iexact=city)
    doctors = sorted(qs, key=lambda d: (float(d.rating), d.review_count), reverse=True)[:limit]
    return [
        {
            "type": "doctor",
            "id": d.id,
            "name": d.name,
            "specialty": d.specialty.name,
            "hospital": d.hospital.name,
            "city": d.hospital.city,
            "fee": f"{d.consultation_fee:.0f}",
            "rating": f"{d.rating}",
            "review_count": d.review_count,
            "experience_years": d.experience_years,
        }
        for d in doctors
    ]


def medicine_card(med, note=""):
    return {
        "type": "medicine",
        "id": med.id,
        "name": med.name,
        "pack_size": med.pack_size,
        "price": f"{med.price:.2f}",
        "mrp": f"{med.mrp:.2f}",
        "in_stock": med.stock > 0,
        "icon": med.category.icon,
        "note": note,
    }


def suggest_otc(text, user=None, lang="en"):
    """
    Returns (topics, cards, warnings). Only OTC items, filtered by the patient's profile.
    `text` must already be expanded to English keywords.
    """
    S = i18n.S(lang)
    topics = [rule for rule in K.OTC_RULES if any_of(text, rule["keywords"])]
    if not topics:
        return [], [], []
    hp = health_of(user)
    allergies = hp.allergies.lower() if hp and hp.allergies else ""
    pregnant_in_text = any_of(text, K.PREGNANCY_WORDS)

    names = []
    for rule in topics:
        for name in rule["medicines"]:
            if name not in names:
                names.append(name)
    meds = {m.name: m for m in Medicine.objects.select_related("category").filter(name__in=names, requires_prescription=False)}

    cards, warnings = [], []
    for name in names:
        med = meds.get(name)
        if not med:
            continue
        blocked = None
        for word in K.ALLERGY_GROUPS.get(name, []) + [t for t in re.findall(r"[a-z]+", name.lower()) if len(t) > 5]:
            if word and word in allergies:
                blocked = S["skipped_allergy"].format(name=name, word=word)
                break
        if not blocked and hp:
            for field in K.CAUTIONS.get(name, {}):
                if getattr(hp, field, False):
                    if name == "Cough Syrup 100 ml":
                        warnings.append(S["syrup_diabetes"])
                    else:
                        blocked = S["skipped_condition"].format(name=name, reason=S["reasons"].get(field, field))
                    break
        if not blocked and pregnant_in_text and name == "Ibuprofen 400 mg Tablet":
            blocked = S["skipped_pregnancy"].format(name=name)
        if blocked:
            warnings.append(blocked)
            continue
        cards.append(medicine_card(med))
    return topics, cards, warnings


def my_appointments(user):
    today = timezone.localdate()
    qs = (
        Appointment.objects.filter(patient=user, status__in=Appointment.ACTIVE_STATUSES, date__gte=today)
        .select_related("doctor__hospital")
        .order_by("date", "time")[:3]
    )
    return [
        {
            "id": a.id,
            "doctor": a.doctor.name,
            "hospital": a.doctor.hospital.name,
            "date": a.date.strftime("%a, %d %b"),
            "time": a.time.strftime("%I:%M %p").lstrip("0"),
            "status": a.status,
        }
        for a in qs
    ]


def my_orders(user):
    return [
        {"id": o.id, "status": o.status, "total": f"{o.total:.0f}", "items": o.items.count()}
        for o in Order.objects.filter(user=user).exclude(status="pending_payment").prefetch_related("items")[:3]
    ]


def last_prescription(user):
    return (
        Appointment.objects.filter(patient=user, status="completed")
        .exclude(prescription="")
        .select_related("doctor")
        .order_by("-date", "-time")
        .first()
    )


def faq_answer(text):
    """Returns (index, item) of the best FAQ match, or (None, None)."""
    best, best_i, best_hits = None, None, 0
    for i, item in enumerate(K.FAQ):
        hits = sum(1 for kw in item["keywords"] if has(text, kw.strip()))
        if hits > best_hits:
            best, best_i, best_hits = item, i, hits
    return best_i, best


def localize_links(links, lang):
    return [{**link, "label": i18n.link_label(lang, link["label"])} for link in links]


# ------------------------------------------------------------------ main entry point
def respond(user, message, attachment_text="", use_last_prescription=False, lang="auto"):
    lang = i18n.detect_language(message or "", lang)
    S = i18n.S(lang)
    text = i18n.expand(message or "").strip()
    is_patient = bool(user and getattr(user, "role", None) == "patient")
    first_name = (user.first_name if user else "") or ""
    login_link = [{"label": i18n.link_label(lang, "Log in"), "to": "/login"}]

    # 1) Safety first: emergencies and self-harm
    if any_of(text, K.SELF_HARM):
        r = new_response(S["self_harm"].format(mental=K.MENTAL_HEALTH_LINE), lang)
        r["urgent"] = True
        return r
    if any_of(text, K.RED_FLAGS):
        r = new_response(S["emergency"], lang)
        r["urgent"] = True
        city = user_city(user, text)
        hospitals = Hospital.objects.filter(emergency_available=True)
        if city and hospitals.filter(city__iexact=city).exists():
            hospitals = hospitals.filter(city__iexact=city)
        r["links"] = [{"label": S["er_hospital"].format(name=h.name, phone=h.phone), "to": f"/hospitals/{h.id}"} for h in hospitals[:3]]
        return r

    # 2) Prescription -> cart
    wants_rx = (
        bool(attachment_text)
        or use_last_prescription
        or (has(text, "prescription") and any_of(text, ["add", "cart", "order", "buy", "upload", "attach", "last", "my", "medicines from"]))
    )
    if wants_rx:
        source = attachment_text
        origin = S["origin_attached"]
        if not source:
            if not is_patient:
                return {**new_response(S["login_for_rx"], lang), "links": login_link}
            appt = last_prescription(user)
            if not appt:
                return new_response(S["no_rx"], lang)
            source = appt.prescription
            origin = S["origin_last"].format(doctor=appt.doctor.name, date=appt.date.strftime("%d %b"))
        result = match_prescription(source)
        if not result["matches"]:
            r = new_response(S["rx_no_match"].format(origin=origin), lang)
            if result["unmatched"]:
                r["reply"] += "\n\n" + S["rx_saw"].format(items="; ".join(result["unmatched"][:5]))
            return r
        n = len(result["matches"])
        reply = (S["rx_found_one"] if n == 1 else S["rx_found_many"]).format(n=n, origin=origin)
        if any(m["requires_prescription"] for m in result["matches"]):
            reply += S["rx_note"]
        if result["unmatched"]:
            reply += "\n\n" + S["rx_missing"].format(items=", ".join(result["unmatched"][:4]))
        r = new_response(reply, lang)
        r["prescription"] = result
        if not is_patient:
            r["links"] = [{"label": S["rx_login_link"], "to": "/login"}]
        return r

    # 3) Personal status questions
    if any_of(text, ["my appointment", "next appointment", "upcoming appointment", "when is my", "my booking"]):
        if not is_patient:
            return {**new_response(S["appts_login"], lang), "links": login_link}
        appts = my_appointments(user)
        if not appts:
            r = new_response(S["appts_none"], lang)
            r["quick_replies"] = S["quick_find"]
            return r
        lines = [
            S["appt_line"].format(doctor=a["doctor"], date=a["date"], time=a["time"], hospital=a["hospital"], status=S["status"].get(a["status"], a["status"]))
            for a in appts
        ]
        r = new_response(S["appts_header"] + "\n" + "\n".join(lines), lang)
        r["links"] = [{"label": i18n.link_label(lang, "My appointments"), "to": "/appointments"}]
        return r
    if any_of(text, ["my order", "where is my order", "order status", "track", "delivery status"]):
        if not is_patient:
            return {**new_response(S["orders_login"], lang), "links": login_link}
        orders = my_orders(user)
        if not orders:
            return {**new_response(S["orders_none"], lang), "links": [{"label": i18n.link_label(lang, "Pharmacy"), "to": "/medicines"}]}
        lines = [S["order_line"].format(id=o["id"], items=o["items"], total=o["total"], status=S["status"].get(o["status"], o["status"])) for o in orders]
        r = new_response(S["orders_header"] + "\n" + "\n".join(lines), lang)
        r["links"] = [{"label": i18n.link_label(lang, "Track orders"), "to": "/orders"}]
        return r

    # 4) Symptoms -> specialist + OTC suggestions
    specialties = detect_specialties(text)
    wants_doctor = any_of(text, ["which doctor", "what doctor", "specialist", "doctor for", "whom should i", "who should i", "consult", "see a doctor"])
    is_child = any_of(text, K.CHILD_WORDS)
    is_pregnant = any_of(text, K.PREGNANCY_WORDS)
    topics, med_cards, warnings = suggest_otc(text, user, lang) if not (is_child or is_pregnant) else ([], [], [])

    if specialties or topics:
        r = new_response("", lang)
        parts = []
        if is_child:
            specialties = ["Pediatrics"] + [s for s in specialties if s != "Pediatrics"]
            parts.append(S["child_note"])
        elif is_pregnant:
            specialties = ["Gynecology"] + [s for s in specialties if s != "Gynecology"]
            parts.append(S["pregnancy_note"])

        if topics and not wants_doctor:
            texts = [i18n.otc_text(lang, t) for t in topics[:2]]
            if med_cards:
                parts.append(S["otc_intro"].format(labels=S["and"].join(label for label, _, _ in texts)))
            for _, advice, see_doctor in texts:
                parts.append(S["tip"].format(advice=advice, see_doctor=see_doctor))
            parts.extend(warnings)
            if med_cards:
                parts.append(f"_{S['footer']}_")
            r["cards"].extend(med_cards[:4])

        city = user_city(user, text)
        if specialties:
            spec = specialties[0]
            doctors = find_doctors(spec, city)
            if doctors:
                where = S["where"].format(city=city) if city and any(d["city"] == city for d in doctors) else ""
                title = i18n.specialist_title(lang, spec, K.SPECIALIST_TITLE.get(spec, spec))
                key = "if_not_improve" if (topics and not wants_doctor and not (is_child or is_pregnant)) else "right_doctor"
                parts.append(S[key].format(title=title, where=where))
                r["cards"].extend(doctors)
                r["links"].append({"label": S["all_doctors"].format(spec=spec, title=title), "to": f"/doctors?search={spec}"})
        r["reply"] = "\n\n".join(parts)
        r["quick_replies"] = S["quick_after"]
        return r

    # 5) Website help
    index, faq = faq_answer(text)
    if faq:
        r = new_response(i18n.faq_text(lang, index, faq["answer"]), lang)
        r["links"] = localize_links(faq["links"], lang)
        return r

    # 6) Greeting / fallback
    hello = S["hello"].format(name=f" {first_name}" if first_name else "", assistant=K.ASSISTANT_NAME)
    if any_of(text, K.GREETINGS) or not text:
        r = new_response(hello + S["capabilities"], lang)
    else:
        r = new_response(S["fallback"], lang)
    r["quick_replies"] = S["quick_default"]
    return r
