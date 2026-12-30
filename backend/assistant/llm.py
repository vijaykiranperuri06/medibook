"""
Optional AI mode for Siri using the Anthropic Messages API (Claude) with tool use.

Enable by putting ANTHROPIC_API_KEY=... in backend/.env. Without a key Siri uses the
offline engine (engine.py). The model never invents doctors or medicines: it can only
answer from the same tools the offline engine uses, so suggestions always come from our
own database and pass the same safety filters.
"""
import json
import logging
import re

import requests
from django.conf import settings

from accounts.models import CONDITION_FIELDS
from hospitals.models import Specialty

from . import engine, i18n
from . import knowledge as K
from .prescription import match_prescription

logger = logging.getLogger(__name__)
API_URL = "https://api.anthropic.com/v1/messages"
MAX_STEPS = 5
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


class LLMError(Exception):
    pass


def is_enabled():
    return bool(getattr(settings, "ANTHROPIC_API_KEY", ""))


def _tools():
    specialties = list(Specialty.objects.values_list("name", flat=True))
    return [
        {
            "name": "find_doctors",
            "description": "Find top-rated MediBook doctors for a specialty. Use when the patient asks which doctor to see or describes symptoms.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "specialty": {"type": "string", "enum": specialties},
                    "city": {"type": "string", "description": "Optional city to prefer"},
                },
                "required": ["specialty"],
            },
        },
        {
            "name": "suggest_otc_medicines",
            "description": "Get safe over-the-counter items from the MediBook pharmacy for minor problems (fever, cold, cough, acidity, aches, rash, cuts...). Already filtered by the patient's allergies and conditions. Never suggest medicines that this tool does not return.",
            "input_schema": {
                "type": "object",
                "properties": {"symptoms": {"type": "string", "description": "Patient's symptoms in plain words"}},
                "required": ["symptoms"],
            },
        },
        {
            "name": "match_prescription",
            "description": "Match medicine lines from a prescription (read from an attached image or typed by the patient) to the MediBook pharmacy so the patient can add them to the cart.",
            "input_schema": {
                "type": "object",
                "properties": {"text": {"type": "string", "description": "One medicine per line, as written (name, strength, quantity)"}},
                "required": ["text"],
            },
        },
        {
            "name": "use_last_prescription",
            "description": "Load the patient's most recent prescription from a MediBook consultation and match it to the pharmacy.",
            "input_schema": {"type": "object", "properties": {}},
        },
        {"name": "my_appointments", "description": "The patient's upcoming appointments.", "input_schema": {"type": "object", "properties": {}}},
        {"name": "my_orders", "description": "The patient's latest medicine orders and their status.", "input_schema": {"type": "object", "properties": {}}},
        {
            "name": "site_help",
            "description": "Official answers about using MediBook: booking, cancelling, refunds, payments, delivery, health profile, feedback, support.",
            "input_schema": {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]},
        },
    ]


LANGUAGE_RULE = {
    "en": "Reply in English.",
    "hi": "Reply in Hindi (Devanagari script), simple everyday Hindi. Keep medicine and doctor names in English.",
    "te": "Reply in Telugu (Telugu script), simple everyday Telugu. Keep medicine and doctor names in English.",
}


def _system_prompt(user, lang="en"):
    lines = [
        f"You are {K.ASSISTANT_NAME}, the friendly assistant inside MediBook, an Indian healthcare website for booking doctors, browsing hospitals and ordering medicines.",
        "Speak simply and warmly. Keep replies under 120 words. Use **bold** sparingly and '-' bullets.",
        "Rules:",
        "- You are not a doctor. Never diagnose with certainty; say what it may be and recommend the right specialist via find_doctors.",
        "- Only suggest medicines returned by suggest_otc_medicines. Never suggest prescription-only medicines, never give doses beyond 'as directed on the pack or by your pharmacist'.",
        "- No medicine suggestions for children or pregnancy: recommend a paediatrician or gynaecologist instead.",
        f"- Danger signs (chest pain, breathing trouble, stroke signs, heavy bleeding, fainting): tell them to call {K.EMERGENCY_NUMBER} / {K.AMBULANCE_NUMBER} immediately.",
        "- For a prescription image: read every medicine line (name, strength, quantity) and call match_prescription with them. If unreadable, say so.",
        "- The website shows doctor/medicine cards from your tool calls under your reply, so don't repeat every detail; summarise.",
        "- Use site_help for questions about how the website works.",
        "- Always call tools with ENGLISH words (translate the patient's Hindi/Telugu symptoms first).",
        LANGUAGE_RULE.get(lang, LANGUAGE_RULE["en"]),
    ]
    if user and getattr(user, "role", None) == "patient":
        hp = engine.health_of(user)
        profile = [f"Patient: {user.first_name or user.username}"]
        if user.age:
            profile.append(f"age {user.age}")
        if hp:
            conds = [label for f, label in CONDITION_FIELDS if getattr(hp, f)]
            if conds:
                profile.append("conditions: " + ", ".join(conds))
            if hp.allergies:
                profile.append("allergies: " + hp.allergies)
        city = engine.user_city(user)
        if city:
            profile.append(f"city: {city}")
        lines.append("Context — " + "; ".join(profile) + ". Take this into account.")
    else:
        lines.append("The visitor is not logged in as a patient; personal data tools will ask them to log in.")
    return "\n".join(lines)


def _run_tool(name, args, user, acc, lang="en"):
    is_patient = bool(user and getattr(user, "role", None) == "patient")
    if name == "find_doctors":
        cards = engine.find_doctors(args.get("specialty", ""), args.get("city") or engine.user_city(user))
        acc["cards"].extend(c for c in cards if c not in acc["cards"])
        return {"doctors": [{k: c[k] for k in ("name", "hospital", "city", "fee", "rating")} for c in cards]}
    if name == "suggest_otc_medicines":
        topics, cards, warnings = engine.suggest_otc(i18n.expand(args.get("symptoms", "")), user, lang)
        acc["cards"].extend(c for c in cards if c not in acc["cards"])
        texts = [i18n.otc_text(lang, t) for t in topics]
        return {
            "medicines": [c["name"] for c in cards],
            "advice": [advice for _, advice, _ in texts],
            "see_doctor_if": [see for _, _, see in texts],
            "warnings": warnings,
            "footer": i18n.S(lang)["footer"],
        }
    if name in ("match_prescription", "use_last_prescription"):
        if name == "use_last_prescription":
            if not is_patient:
                return {"error": "Not logged in as a patient."}
            appt = engine.last_prescription(user)
            if not appt:
                return {"error": "No MediBook prescription found."}
            text = appt.prescription
        else:
            text = args.get("text", "")
        result = match_prescription(text)
        acc["prescription"] = result
        return {"matched": [m["name"] for m in result["matches"]], "not_in_store": result["unmatched"]}
    if name == "my_appointments":
        return {"appointments": engine.my_appointments(user)} if is_patient else {"error": "Please log in as a patient."}
    if name == "my_orders":
        return {"orders": engine.my_orders(user)} if is_patient else {"error": "Please log in as a patient."}
    if name == "site_help":
        index, faq = engine.faq_answer(i18n.expand(args.get("question", "")))
        if faq:
            acc["links"].extend(link for link in engine.localize_links(faq["links"], lang) if link not in acc["links"])
            return {"answer": i18n.faq_text(lang, index, faq["answer"])}
        return {"answer": "No specific help article found."}
    return {"error": f"Unknown tool {name}"}


def _image_block(data_url):
    match = re.match(r"^data:(image/[a-z]+);base64,(.+)$", data_url or "", re.S)
    if not match or match.group(1) not in IMAGE_TYPES:
        raise LLMError("Unsupported image format.")
    return {"type": "image", "source": {"type": "base64", "media_type": match.group(1), "data": match.group(2)}}


def respond(user, message, history=None, image=None, attachment_text="", lang="en"):
    messages = []
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = str(turn.get("content", ""))[:2000]
        if role in ("user", "assistant") and content:
            if messages and messages[-1]["role"] == role:
                messages[-1]["content"] += "\n" + content
            else:
                messages.append({"role": role, "content": content})
    while messages and messages[0]["role"] != "user":
        messages.pop(0)

    current = []
    if image:
        current.append(_image_block(image))
    text = message or ("Please read this prescription and add the medicines to my cart." if image else "")
    if attachment_text:
        text += f"\n\nAttached prescription text:\n{attachment_text}"
    current.append({"type": "text", "text": text or "Hi"})
    if messages and messages[-1]["role"] == "user":
        messages.pop()  # drop a dangling unanswered turn so roles alternate
    messages.append({"role": "user", "content": current})

    acc = engine.new_response(lang=lang)
    tools = _tools()
    for _ in range(MAX_STEPS):
        try:
            response = requests.post(
                API_URL,
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": settings.ASSISTANT_MODEL,
                    "max_tokens": 700,
                    "system": _system_prompt(user, lang),
                    "tools": tools,
                    "messages": messages,
                },
                timeout=45,
            )
        except requests.RequestException as exc:
            raise LLMError(str(exc)) from exc
        if response.status_code >= 400:
            logger.warning("Anthropic API error %s: %s", response.status_code, response.text[:300])
            raise LLMError(f"AI service error ({response.status_code})")
        data = response.json()
        content = data.get("content", [])
        if data.get("stop_reason") == "tool_use":
            messages.append({"role": "assistant", "content": content})
            results = []
            for block in content:
                if block.get("type") == "tool_use":
                    output = _run_tool(block["name"], block.get("input") or {}, user, acc, lang)
                    results.append({"type": "tool_result", "tool_use_id": block["id"], "content": json.dumps(output, default=str)})
            messages.append({"role": "user", "content": results})
            continue
        acc["reply"] = "".join(b.get("text", "") for b in content if b.get("type") == "text").strip()
        return acc
    raise LLMError("The assistant took too many steps.")
