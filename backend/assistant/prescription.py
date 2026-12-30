"""
Match prescription text (typed, OCR'd from a photo, or written by a MediBook doctor)
to medicines in our catalogue.
"""
import re
from difflib import SequenceMatcher

from pharmacy.models import Medicine

STOP_WORDS = {
    "mg", "ml", "g", "mcg", "iu", "tablet", "tablets", "tab", "tabs", "capsule", "capsules", "cap", "caps",
    "syrup", "liquid", "gel", "cream", "lotion", "strip", "strips", "pack", "of", "bottle", "tube", "box",
    "the", "and", "with", "for", "once", "twice", "daily", "day", "days", "night", "morning", "after", "before",
    "food", "meal", "meals", "chewable", "sachet", "sachets", "unit", "units", "pain", "relief", "orange",
    # generic words that appear on prescriptions but don't identify a medicine
    "test", "tests", "strip", "strips", "blood", "report", "profile", "lipid", "review", "follow", "drops",
}
# Words that look like a medicine line even if we don't stock it
MED_LINE_HINT = re.compile(r"\b(\d+\s?(mg|mcg|ml|g|iu)|tab|tablet|cap|capsule|syrup|inj|drops?|ointment|gel)\b", re.I)


def _tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t]


def _numbers(text):
    return set(re.findall(r"\d+", text))


def _aliases(medicine):
    """Distinctive words for a medicine: from its name and its composition."""
    words = set()
    for source in (medicine.name, medicine.composition):
        for token in _tokens(source):
            if token not in STOP_WORDS and not token.isdigit() and len(token) >= 3:
                words.add(token)
    return words


def _similar(a, b):
    if a == b:
        return 1.0
    if len(a) < 5 or len(b) < 5:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _quantity(line):
    m = re.search(
        r"(?:qty|quantity)\s*[:\-]?\s*(\d{1,2})"          # qty 2
        r"|[x×]\s?(\d{1,2})\b(?!\s*(?:days?|weeks?|months?|times?))"  # x2 (but not "x 5 days")
        r"|\b(\d{1,2})\s*(?:strips?|packs?|bottles?|boxes?|tubes?)\b",  # 2 strips
        line,
        re.I,
    )
    if not m:
        return 1
    value = next(g for g in m.groups() if g)
    return max(1, min(10, int(value)))


def match_prescription(text):
    """
    Returns {"matches": [...], "unmatched": [...]} where each match is
    {medicine_id, name, pack_size, price, requires_prescription, in_stock, quantity, matched_text, confidence}.
    """
    catalogue = list(Medicine.objects.select_related("category"))
    alias_map = {m.id: _aliases(m) for m in catalogue}
    matches, unmatched, seen = [], [], set()

    lines = [ln.strip(" -•*\t") for ln in re.split(r"[\n;]+", text or "") if ln.strip()]
    for line in lines:
        line_tokens = [t for t in _tokens(line) if t not in STOP_WORDS]
        if not line_tokens:
            continue
        line_numbers = _numbers(line)
        best, best_score = None, 0.0
        for med in catalogue:
            hit = 0.0
            for alias in alias_map[med.id]:
                for tok in line_tokens:
                    sim = _similar(alias, tok)
                    if sim >= 0.82:
                        hit = max(hit, sim)
            if hit == 0:
                continue
            score = hit
            if _numbers(med.name) & line_numbers:
                score += 0.5  # strength matches, e.g. "650"
            name_tokens = [t for t in _tokens(med.name) if t not in STOP_WORDS and not t.isdigit()]
            if any(_similar(a, t) >= 0.82 for a in name_tokens for t in line_tokens):
                score += 0.05  # the line names this medicine itself, not just its salt
            if score > best_score:
                best, best_score = med, score
        if best and best_score >= 0.82:
            if best.id in seen:
                continue
            seen.add(best.id)
            matches.append(
                {
                    "medicine_id": best.id,
                    "name": best.name,
                    "pack_size": best.pack_size,
                    "price": f"{best.price:.2f}",
                    "requires_prescription": best.requires_prescription,
                    "in_stock": best.stock > 0,
                    "quantity": _quantity(line),
                    "matched_text": line[:120],
                    "confidence": "high" if best_score >= 1.3 else "medium",
                }
            )
        elif MED_LINE_HINT.search(line):
            unmatched.append(line[:120])
    return {"matches": matches, "unmatched": unmatched}
