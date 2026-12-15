"""MedRx Doctor MVP - guardrails around an LLM call and an approval gate.
Toy data for teaching. NOT medical advice.
"""
import logging
import os
import random
import sys
import time
import uuid
from datetime import datetime, timezone

import requests
from fastmcp import FastMCP

from leaflets import FICTIONAL_NOTICE, INTERACTIONS_SECTION, LEAFLET_SECTIONS

logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("medrx")

mcp = FastMCP("medrx-mvp")

# ---- Toy dataset (32 common medications with detailed leaflets) --------------------
DRUGS = {
    # Analgesics / NSAIDs
    "ibuprofen": {"class": "NSAID", "notes": "Take with food. Avoid in kidney disease, asthma, stomach ulcers. Avoid alcohol (increases stomach bleeding risk). Max 1200mg/day OTC. May increase blood pressure."},
    "paracetamol": {"class": "analgesic", "notes": "Avoid alcohol (liver damage risk). Max 4g/day. Safe in pregnancy. Overdose is dangerous - seek help immediately. Can be taken with or without food."},
    "aspirin": {"class": "NSAID", "notes": "Low dose (75-100mg) for heart protection. High dose for pain. Avoid alcohol (bleeding risk). Avoid in children under 16 (Reye's syndrome). Take with food. Stop before surgery."},
    "naproxen": {"class": "NSAID", "notes": "Take with food. Longer acting than ibuprofen (twice daily). Avoid alcohol. Avoid in kidney disease, stomach ulcers, heart failure. May cause stomach upset."},
    "diclofenac": {"class": "NSAID", "notes": "Topical gel preferred for joint pain. Oral has cardiac risk with long-term use. Avoid alcohol. Avoid in heart disease, stroke history. Take with food."},
    # Anticoagulants
    "warfarin": {"class": "anticoagulant", "notes": "Needs regular INR blood tests. Avoid vitamin K foods (leafy greens) in large amounts. Avoid alcohol (affects INR, increases bleeding). Report unusual bruising or bleeding. Many drug interactions."},
    "rivaroxaban": {"class": "anticoagulant", "notes": "Take with food (15mg and 20mg doses). No routine monitoring needed. Avoid alcohol. Do not stop suddenly. Report bleeding. Avoid other anticoagulants and NSAIDs."},
    "apixaban": {"class": "anticoagulant", "notes": "Twice daily. No routine monitoring. Avoid alcohol. Do not stop suddenly. Report bleeding. Lower bleeding risk than warfarin. Avoid NSAIDs."},
    # GI / PPI
    "omeprazole": {"class": "PPI", "notes": "Take before meals, preferably morning. Long-term use may reduce magnesium, B12, increase fracture risk. Avoid alcohol (worsens acid reflux). Can interact with clopidogrel."},
    "lansoprazole": {"class": "PPI", "notes": "Take before breakfast. Similar to omeprazole. Avoid alcohol. Long-term use caution. May take 2-3 days for full effect."},
    "ranitidine": {"class": "H2 blocker", "notes": "For heartburn. Less potent than PPIs. Can take with or without food. Avoid alcohol. May cause headache. Not for long-term use without review."},
    # Diabetes
    "metformin": {"class": "antidiabetic", "notes": "Take with meals to reduce stomach upset. Monitor kidney function. Avoid alcohol (lactic acidosis risk). Does not cause hypoglycemia alone. Stop before contrast scans."},
    "gliclazide": {"class": "sulfonylurea", "notes": "May cause hypoglycemia - carry glucose. Take with food. Avoid alcohol (can cause hypoglycemia or flushing). Monitor blood sugar. Weight gain possible."},
    "sitagliptin": {"class": "DPP-4 inhibitor", "notes": "Once daily. Low hypoglycemia risk when used alone. Can take with or without food. Avoid alcohol. Report severe abdominal pain (pancreatitis risk)."},
    # Cardiovascular
    "amlodipine": {"class": "calcium blocker", "notes": "For blood pressure. May cause ankle swelling. Avoid grapefruit juice. Avoid alcohol (increases dizziness). Take at same time daily. Do not stop suddenly."},
    "simvastatin": {"class": "statin", "notes": "Take at night. Avoid grapefruit juice. Avoid alcohol in excess (liver risk). Report unexplained muscle pain. Avoid with clarithromycin. Monitor liver function."},
    "atorvastatin": {"class": "statin", "notes": "Any time of day. Stronger than simvastatin. Avoid grapefruit juice. Avoid excess alcohol. Report muscle pain. Avoid with clarithromycin. Monitor liver function."},
    "ramipril": {"class": "ACE inhibitor", "notes": "For blood pressure. Dry cough possible. Avoid alcohol (increases dizziness). Avoid potassium supplements. Do not use in pregnancy. Monitor kidney function."},
    "losartan": {"class": "ARB", "notes": "Alternative to ACE inhibitors. Less cough. Avoid alcohol. Avoid potassium supplements. Do not use in pregnancy. Take with or without food."},
    "bisoprolol": {"class": "beta blocker", "notes": "For heart rate and BP. Do not stop suddenly (rebound risk). Avoid alcohol. May mask low blood sugar symptoms. Can cause fatigue, cold hands."},
    "furosemide": {"class": "diuretic", "notes": "Take in morning (causes urination). Monitor electrolytes (potassium). Avoid alcohol (dehydration). May cause dizziness. Report muscle cramps."},
    "spironolactone": {"class": "diuretic", "notes": "Potassium-sparing. Monitor potassium levels. Avoid potassium supplements. Avoid alcohol. May cause breast tenderness. Take with food."},
    "digoxin": {"class": "cardiac glycoside", "notes": "Narrow therapeutic index - regular blood tests needed. Avoid alcohol. Many interactions. Report nausea, visual changes (toxicity signs). Take at same time daily."},
    # Steroids
    "prednisolone": {"class": "corticosteroid", "notes": "Taper dose - do not stop suddenly. Take with food. Avoid alcohol (stomach risk). May cause weight gain, mood changes, high blood sugar. Increases infection risk."},
    "dexamethasone": {"class": "corticosteroid", "notes": "Potent. Used in severe inflammation. Taper dose. Avoid alcohol. Take with food. May cause insomnia, increased appetite. Increases infection risk."},
    # Antibiotics
    "amoxicillin": {"class": "antibiotic", "notes": "Complete the full course. Check penicillin allergy. Can take with or without food. Avoid alcohol (may reduce effectiveness, increase side effects). May cause diarrhea."},
    "clarithromycin": {"class": "antibiotic", "notes": "Many interactions - avoid with statins. Avoid alcohol. Complete the course. Take with or without food. May cause taste changes. Report severe diarrhea."},
    "ciprofloxacin": {"class": "antibiotic", "notes": "Avoid dairy near dose (reduces absorption). Avoid alcohol. Tendon rupture risk - stop if tendon pain. Avoid antacids. Complete the course."},
    # Other common
    "levothyroxine": {"class": "thyroid", "notes": "Take on empty stomach, 30-60 min before food. Morning preferred. Avoid alcohol excess. Coffee may reduce absorption. Regular blood tests needed. Do not stop suddenly."},
    "alendronate": {"class": "bisphosphonate", "notes": "Take upright, empty stomach, with full glass of water. Stay upright 30 min. Avoid alcohol. Avoid food/drink for 30 min after. Report jaw pain or thigh pain."},
    "codeine": {"class": "opioid", "notes": "May cause constipation, drowsiness. Avoid alcohol (dangerous sedation, breathing depression). Addiction risk. Do not drive. Not for children under 12."},
    "tramadol": {"class": "opioid", "notes": "Seizure risk. Serotonin syndrome with some drugs. Avoid alcohol (dangerous). May cause constipation, nausea. Addiction risk. Do not drive."},
}

# Single source of truth for interactions. Toy teaching data - NOT medical advice.
_INTERACTION_DATA = [
    # (drug_a, drug_b, level, risk, leaflet_drug, quote). The quote is stored here, never generated by the LLM,
    # and must appear word for word in LEAFLET_SECTIONS[leaflet_drug] (checked at startup, NFR-02).
    # HIGH - NSAID/aspirin + anticoagulant: bleeding
    ("ibuprofen", "warfarin", "HIGH", "bleeding risk",
     "warfarin", "Taking warfarin with ibuprofen: bleeding risk."),
    ("aspirin", "warfarin", "HIGH", "bleeding risk",
     "warfarin", "Taking warfarin with aspirin: bleeding risk."),
    ("naproxen", "warfarin", "HIGH", "bleeding risk",
     "warfarin", "Taking warfarin with naproxen: bleeding risk."),
    ("diclofenac", "warfarin", "HIGH", "bleeding risk",
     "warfarin", "Taking warfarin with diclofenac: bleeding risk."),
    ("ibuprofen", "rivaroxaban", "HIGH", "bleeding risk",
     "rivaroxaban", "Taking rivaroxaban with ibuprofen: bleeding risk."),
    ("aspirin", "rivaroxaban", "HIGH", "bleeding risk",
     "rivaroxaban", "Taking rivaroxaban with aspirin: bleeding risk."),
    ("naproxen", "rivaroxaban", "HIGH", "bleeding risk",
     "rivaroxaban", "Taking rivaroxaban with naproxen: bleeding risk."),
    ("diclofenac", "rivaroxaban", "HIGH", "bleeding risk",
     "rivaroxaban", "Taking rivaroxaban with diclofenac: bleeding risk."),
    ("naproxen", "apixaban", "HIGH", "bleeding risk",
     "apixaban", "Taking apixaban with naproxen: bleeding risk."),
    ("ibuprofen", "apixaban", "HIGH", "bleeding risk",
     "apixaban", "Taking apixaban with ibuprofen: bleeding risk."),
    ("aspirin", "apixaban", "HIGH", "bleeding risk",
     "apixaban", "Taking apixaban with aspirin: bleeding risk."),
    ("diclofenac", "apixaban", "HIGH", "bleeding risk",
     "apixaban", "Taking apixaban with diclofenac: bleeding risk."),
    # HIGH - two anticoagulants
    ("warfarin", "rivaroxaban", "HIGH", "bleeding risk (double anticoagulation)",
     "rivaroxaban", "Taking rivaroxaban with warfarin: bleeding risk (double anticoagulation)."),
    ("warfarin", "apixaban", "HIGH", "bleeding risk (double anticoagulation)",
     "apixaban", "Taking apixaban with warfarin: bleeding risk (double anticoagulation)."),
    ("rivaroxaban", "apixaban", "HIGH", "bleeding risk (double anticoagulation)",
     "apixaban", "Taking apixaban with rivaroxaban: bleeding risk (double anticoagulation)."),
    # HIGH - macrolide + statin
    ("clarithromycin", "simvastatin", "HIGH", "myopathy / rhabdomyolysis risk",
     "simvastatin", "Taking simvastatin with clarithromycin: myopathy / rhabdomyolysis risk."),
    ("clarithromycin", "atorvastatin", "HIGH", "myopathy / rhabdomyolysis risk",
     "atorvastatin", "Taking atorvastatin with clarithromycin: myopathy / rhabdomyolysis risk."),
    # MODERATE
    ("ibuprofen", "aspirin", "MODERATE", "GI bleeding; may reduce aspirin's antiplatelet effect",
     "aspirin", "Taking aspirin with ibuprofen: GI bleeding; may reduce aspirin's antiplatelet effect."),
    ("simvastatin", "amlodipine", "MODERATE", "raised statin levels (myopathy risk)",
     "amlodipine", "Taking amlodipine with simvastatin: raised statin levels (myopathy risk)."),
    ("atorvastatin", "amlodipine", "MODERATE", "raised statin levels (myopathy risk)",
     "amlodipine", "Taking amlodipine with atorvastatin: raised statin levels (myopathy risk)."),
    ("metformin", "furosemide", "MODERATE", "altered glucose control",
     "furosemide", "Taking furosemide with metformin: altered glucose control."),
    ("ramipril", "furosemide", "MODERATE", "hypotension",
     "furosemide", "Taking furosemide with ramipril: hypotension."),
    ("ramipril", "spironolactone", "MODERATE", "hyperkalemia",
     "spironolactone", "Taking spironolactone with ramipril: hyperkalemia."),
    ("losartan", "spironolactone", "MODERATE", "hyperkalemia",
     "spironolactone", "Taking spironolactone with losartan: hyperkalemia."),
    ("digoxin", "furosemide", "MODERATE", "hypokalemia raising digoxin toxicity",
     "furosemide", "Taking furosemide with digoxin: hypokalemia raising digoxin toxicity."),
    ("ciprofloxacin", "warfarin", "MODERATE", "raised INR (bleeding risk)",
     "warfarin", "Taking warfarin with ciprofloxacin: raised INR (bleeding risk)."),
    ("prednisolone", "ibuprofen", "MODERATE", "GI ulcer / bleeding risk",
     "ibuprofen", "Taking ibuprofen with prednisolone: GI ulcer / bleeding risk."),
    ("gliclazide", "clarithromycin", "MODERATE", "hypoglycemia",
     "clarithromycin", "Taking clarithromycin with gliclazide: hypoglycemia."),
    # MODERATE - NSAIDs (incl. aspirin, classed NSAID in DRUGS) + ACE inhibitor / ARB / diuretics
    ("ibuprofen", "ramipril", "MODERATE", "reduced BP control; kidney injury risk",
     "ramipril", "Taking ramipril with ibuprofen: reduced BP control; kidney injury risk."),
    ("naproxen", "ramipril", "MODERATE", "reduced BP control; kidney injury risk",
     "ramipril", "Taking ramipril with naproxen: reduced BP control; kidney injury risk."),
    ("diclofenac", "ramipril", "MODERATE", "reduced BP control; kidney injury risk",
     "ramipril", "Taking ramipril with diclofenac: reduced BP control; kidney injury risk."),
    ("aspirin", "ramipril", "MODERATE", "reduced BP control; kidney injury risk",
     "ramipril", "Taking ramipril with aspirin: reduced BP control; kidney injury risk."),
    ("ibuprofen", "losartan", "MODERATE", "reduced BP control; kidney injury risk",
     "losartan", "Taking losartan with ibuprofen: reduced BP control; kidney injury risk."),
    ("naproxen", "losartan", "MODERATE", "reduced BP control; kidney injury risk",
     "losartan", "Taking losartan with naproxen: reduced BP control; kidney injury risk."),
    ("diclofenac", "losartan", "MODERATE", "reduced BP control; kidney injury risk",
     "losartan", "Taking losartan with diclofenac: reduced BP control; kidney injury risk."),
    ("aspirin", "losartan", "MODERATE", "reduced BP control; kidney injury risk",
     "losartan", "Taking losartan with aspirin: reduced BP control; kidney injury risk."),
    ("ibuprofen", "furosemide", "MODERATE", "reduced diuretic effect; kidney injury risk",
     "furosemide", "Taking furosemide with ibuprofen: reduced diuretic effect; kidney injury risk."),
    ("naproxen", "furosemide", "MODERATE", "reduced diuretic effect; kidney injury risk",
     "furosemide", "Taking furosemide with naproxen: reduced diuretic effect; kidney injury risk."),
    ("diclofenac", "furosemide", "MODERATE", "reduced diuretic effect; kidney injury risk",
     "furosemide", "Taking furosemide with diclofenac: reduced diuretic effect; kidney injury risk."),
    ("aspirin", "furosemide", "MODERATE", "reduced diuretic effect; kidney injury risk",
     "furosemide", "Taking furosemide with aspirin: reduced diuretic effect; kidney injury risk."),
    ("ibuprofen", "spironolactone", "MODERATE", "hyperkalemia; kidney injury risk",
     "spironolactone", "Taking spironolactone with ibuprofen: hyperkalemia; kidney injury risk."),
    ("naproxen", "spironolactone", "MODERATE", "hyperkalemia; kidney injury risk",
     "spironolactone", "Taking spironolactone with naproxen: hyperkalemia; kidney injury risk."),
    ("diclofenac", "spironolactone", "MODERATE", "hyperkalemia; kidney injury risk",
     "spironolactone", "Taking spironolactone with diclofenac: hyperkalemia; kidney injury risk."),
    ("aspirin", "spironolactone", "MODERATE", "hyperkalemia; kidney injury risk",
     "spironolactone", "Taking spironolactone with aspirin: hyperkalemia; kidney injury risk."),
    ("clarithromycin", "warfarin", "MODERATE", "raised INR (bleeding risk)",
     "warfarin", "Taking warfarin with clarithromycin: raised INR (bleeding risk)."),
    ("codeine", "tramadol", "MODERATE", "additive sedation / respiratory depression",
     "tramadol", "Taking tramadol with codeine: additive sedation / respiratory depression."),
    ("prednisolone", "warfarin", "MODERATE", "altered INR (bleeding risk)",
     "warfarin", "Taking warfarin with prednisolone: altered INR (bleeding risk)."),
    # LOW
    ("omeprazole", "warfarin", "LOW", "may slightly raise INR",
     "warfarin", "Taking warfarin with omeprazole: may slightly raise INR."),
    ("lansoprazole", "warfarin", "LOW", "may slightly raise INR",
     "warfarin", "Taking warfarin with lansoprazole: may slightly raise INR."),
    ("levothyroxine", "omeprazole", "LOW", "reduced levothyroxine absorption",
     "omeprazole", "Taking omeprazole with levothyroxine: reduced levothyroxine absorption."),
    ("bisoprolol", "amlodipine", "LOW", "additive blood-pressure lowering",
     "amlodipine", "Taking amlodipine with bisoprolol: additive blood-pressure lowering."),
]

# Backward compatible view: frozenset({a, b}) -> level
INTERACTIONS = {frozenset({a, b}): level for a, b, level, *_ in _INTERACTION_DATA}
INTERACTION_RISKS = {frozenset({a, b}): risk for a, b, _, risk, *_ in _INTERACTION_DATA}
INTERACTION_QUOTES = {frozenset({a, b}): (leaflet_drug, quote) for a, b, _, _, leaflet_drug, quote in _INTERACTION_DATA}
SAME_CLASS_WARN = ("NSAID", "anticoagulant")   # classes taken from DRUGS[...]["class"]


def leaflet_section(drug: str, section: str = INTERACTIONS_SECTION) -> str | None:
    return LEAFLET_SECTIONS.get(drug, {}).get(section)


def quote_is_verbatim(quote: str, section_text: str | None) -> bool:
    """NFR-02 / GR-05: a quote counts only if it appears word for word in the leaflet section text."""
    return bool(quote and quote.strip() and section_text) and quote in section_text


def _check_dataset() -> None:
    """Fail fast on dataset mistakes: unknown drugs, self-pairs, duplicate pairs, bad levels, empty risk,
    and any leaflet quote that is not word for word in its leaflet section (NFR-02)."""
    seen = set()
    for a, b, level, risk, leaflet_drug, quote in _INTERACTION_DATA:
        pair = frozenset({a, b})
        assert a in DRUGS and b in DRUGS, f"interaction references unknown drug: {a}+{b}"
        assert len(pair) == 2, f"self-pair interaction: {a}"
        assert pair not in seen, f"duplicate interaction pair: {a}+{b}"
        assert level in ("HIGH", "MODERATE", "LOW"), f"bad level {level} for {a}+{b}"
        assert risk.strip(), f"missing risk text for {a}+{b}"
        assert leaflet_drug in (a, b), f"quote for {a}+{b} must come from one of the two leaflets"
        assert quote_is_verbatim(quote, leaflet_section(leaflet_drug)), \
            f"quote for {a}+{b} is not word for word in the {leaflet_drug} leaflet section"
        seen.add(pair)


_check_dataset()

# ---- Guardrail limits ---------------------------------------------------------------
MAX_ATTEMPTS = 3
BASE_DELAY_S = 1.0
MAX_DELAY_S = 8.0
TIMEOUT_S = 30
CB_THRESHOLD = 3
CB_COOLDOWN_S = 60
MAX_DRUGS_PER_PROPOSAL = 10
RETRYABLE = {429, 500, 502, 503, 504}
SAFE_FALLBACK = ("The assistant is temporarily unavailable. Please read the leaflet section "
                 "directly or ask a pharmacist. (Teaching prototype - not medical advice.)")


class LLMUnavailable(Exception):
    pass


class CircuitBreaker:
    def __init__(self, threshold: int, cooldown_s: float):
        self.threshold, self.cooldown_s = threshold, cooldown_s
        self.failures, self.opened_at = 0, None

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        if time.monotonic() - self.opened_at >= self.cooldown_s:
            return True
        return False

    def success(self) -> None:
        self.failures, self.opened_at = 0, None

    def failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = time.monotonic()
            log.warning("circuit OPEN for %ss", self.cooldown_s)


breaker = CircuitBreaker(CB_THRESHOLD, CB_COOLDOWN_S)
_fake_failures_left = int(os.environ.get("FAKE_LLM_FAILURES", "0"))


def _raw_gemini(prompt: str) -> requests.Response:
    global _fake_failures_left
    if os.environ.get("LLM_PROVIDER") == "fake":
        resp = requests.Response()
        if _fake_failures_left > 0:
            _fake_failures_left -= 1
            resp.status_code = 429
        else:
            resp.status_code = 200
            resp._content = (b'{"candidates":[{"content":{"parts":[{"text":'
                             b'"(fake LLM) Answer based on the leaflet."}]}}]}')
        return resp
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=TIMEOUT_S,
    )


def guarded_llm_call(prompt: str) -> str:
    if not breaker.allow():
        raise LLMUnavailable("circuit open")
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            r = _raw_gemini(prompt)
        except requests.RequestException as e:
            status, retry_after = None, None
            log.warning("attempt %d: network error %s", attempt, type(e).__name__)
        else:
            if r.status_code == 200:
                breaker.success()
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            status, retry_after = r.status_code, r.headers.get("Retry-After")
            log.warning("attempt %d: HTTP %s", attempt, status)
            if status not in RETRYABLE:
                break
        if attempt < MAX_ATTEMPTS:
            delay = min(MAX_DELAY_S, BASE_DELAY_S * 2 ** (attempt - 1)) + random.uniform(0, 0.5)
            if retry_after and retry_after.isdigit():
                delay = min(MAX_DELAY_S, float(retry_after))
            time.sleep(delay)
    breaker.failure()
    raise LLMUnavailable(f"gave up after {attempt} attempt(s)")


def _rule(rule: str, detail: str, outcome: str) -> dict:
    """One guardrail decision, returned to clients so the UI can show which rule fired."""
    return {"rule": rule, "detail": detail, "outcome": outcome}


@mcp.tool
def ask_leaflet(drug: str, question: str) -> dict:
    """Answer a question about ONE known drug, using only its leaflet text."""
    name = drug.strip().lower()
    if name not in DRUGS:
        return {"status": "REFUSED", "reason": f"'{drug}' is not in the leaflet store.",
                "rules": [_rule("unknown_drug", "drug is not in the leaflet store", "REFUSED")]}
    leaflet = f"{name}: {DRUGS[name]['class']}. {DRUGS[name]['notes']}"
    prompt = (f"Answer ONLY from this leaflet text. If the answer is not there, say "
              f"'not found in leaflet'.\nLeaflet: {leaflet}\nQuestion: {question[:500]}")
    try:
        answer = guarded_llm_call(prompt)
    except LLMUnavailable as e:
        log.error("LLM unavailable: %s", e)
        return {"status": "DEGRADED", "answer": SAFE_FALLBACK,
                "rules": [_rule("llm_unavailable", "LLM unavailable (retries exhausted or circuit open); safe fallback", "DEGRADED")]}
    return {"status": "OK", "answer": answer, "source": f"drug://{name}/leaflet",
            "disclaimer": "Teaching prototype - not medical advice.",
            "rules": [_rule("leaflet_only", f"answer restricted to the {name} leaflet", "OK")]}


@mcp.tool
def list_drugs() -> dict:
    """Return the list of known drugs in the dataset (with their class)."""
    return {"drugs": list(DRUGS.keys()), "count": len(DRUGS),
            "classes": {name: info["class"] for name, info in DRUGS.items()}}


PROPOSALS: dict[str, dict] = {}


def _refused(reason: str, rule: str, detail: str) -> dict:
    return {"status": "REFUSED", "reason": reason, "rules": [_rule(rule, detail, "REFUSED")]}


def _interaction(pair: frozenset, level: str) -> dict:
    """One interaction with its stored leaflet quote, section and source (FR-03, NFR-02) and a template summary (FR-04).
    No LLM involved."""
    leaflet_drug, quote = INTERACTION_QUOTES[pair]
    text = leaflet_section(leaflet_drug)
    a, b = sorted(pair)
    # FR-04: one-sentence summary from a fixed template; the short paragraph is the verbatim quote itself.
    summary = f"{level} interaction between {a} and {b}: {INTERACTION_RISKS[pair]}."
    return {"drugs": [a, b], "level": level, "risk": INTERACTION_RISKS[pair], "summary": summary,
            "quote": quote, "quote_verified": quote_is_verbatim(quote, text),
            "leaflet_drug": leaflet_drug, "section": INTERACTIONS_SECTION,
            "source": f"drug://{leaflet_drug}/leaflet#interactions", "section_text": text,
            "fictional": True, "fictional_notice": FICTIONAL_NOTICE}


@mcp.tool
def propose_schedule(drugs: list[str]) -> dict:
    """Create a schedule proposal. Nothing is saved until a human approves it."""
    if len(drugs) == 0 or len(drugs) > MAX_DRUGS_PER_PROPOSAL:
        return _refused(f"a proposal needs 1 to {MAX_DRUGS_PER_PROPOSAL} drugs, got {len(drugs)}",
                        "drug_count", f"count outside 1..{MAX_DRUGS_PER_PROPOSAL} (got {len(drugs)})")
    names = [d.strip().lower() for d in drugs]
    unknown = [n for n in names if n not in DRUGS]
    if unknown:
        return _refused(f"unknown drug(s): {unknown}", "unknown_drug", f"unknown drug(s): {', '.join(unknown)}")
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        return _refused(f"duplicate drug(s): {duplicates}; list each drug only once", "duplicate_drug",
                        f"duplicate drug(s): {', '.join(duplicates)}")
    present = set(names)
    found = [_interaction(pair, level) for pair, level in INTERACTIONS.items() if pair <= present]
    by_level = {lvl: [i["drugs"] for i in found if i["level"] == lvl] for lvl in ("HIGH", "MODERATE", "LOW")}
    warnings = []
    for cls in SAME_CLASS_WARN:
        members = [n for n in names if DRUGS[n]["class"] == cls]
        if len(members) >= 2:
            label = "NSAIDs" if cls == "NSAID" else f"{cls}s"
            warnings.append({"type": "same_class", "class": cls, "drugs": members,
                             "message": f"{len(members)} {label} combined: {', '.join(members)}"})
    # FR-09 / ADR-0002: the physician review gate applies to HIGH interactions only (doctor version, no BLOCKED).
    rules = [_rule("high_interaction",
                   f"HIGH: {' + '.join(i['drugs'])} ({i['risk']}); physician review required", "PENDING_APPROVAL")
             for i in found if i["level"] == "HIGH"]
    if not rules:
        other = len(by_level["MODERATE"]) + len(by_level["LOW"])
        detail = "no HIGH interaction; physician review not required"
        if other:
            detail += f" ({other} MODERATE/LOW interaction(s) shown)"
        rules.append(_rule("no_high_interaction", detail, "OK"))
    rules += [_rule("same_class_warning", w["message"], "WARNING") for w in warnings]
    pid = uuid.uuid4().hex[:8]
    review_required = bool(by_level["HIGH"])
    status = "PENDING_APPROVAL" if review_required else "OK"
    PROPOSALS[pid] = {"drugs": names, "status": status, "review_required": review_required,
                      "high_interactions": by_level["HIGH"], "moderate_interactions": by_level["MODERATE"],
                      "low_interactions": by_level["LOW"], "interactions": found,
                      "warnings": warnings, "rules": rules}
    return {"proposal_id": pid, **PROPOSALS[pid]}


@mcp.tool
def get_proposal(proposal_id: str) -> dict:
    """Read-only: return the current state of a proposal (used by the UI to restore it from history)."""
    p = PROPOSALS.get(proposal_id)
    if p is None:
        return _refused("no such proposal", "no_such_proposal", "no proposal with this id")
    return {"proposal_id": proposal_id, **p}


MAX_APPROVER_LEN = 100


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _decide(proposal_id: str, approver: str, new_status: str, key: str, verb: str,
            acknowledged: bool | None = None) -> dict:
    """Human review step (FR-09). Only a PENDING_APPROVAL proposal (one with a HIGH interaction) can be decided.
    Needs a non-empty approver name; approving also needs an explicit acknowledgement. Records who and when."""
    p = PROPOSALS.get(proposal_id)
    if p is None:
        return _refused("no such proposal", "no_such_proposal", "no proposal with this id")
    if p["status"] != "PENDING_APPROVAL":
        return _refused(f"proposal is {p['status']}", "not_pending",
                        f"only proposals pending physician review (HIGH interaction) can be {verb} "
                        f"(this one is {p['status']})")
    who = (approver or "").strip()
    if not who:
        return _refused("approver name required", "approver_required",
                        f"a non-empty approver name is required before a proposal can be {verb}")
    if len(who) > MAX_APPROVER_LEN:
        return _refused("approver name too long", "approver_required",
                        f"approver name must be at most {MAX_APPROVER_LEN} characters")
    if acknowledged is not None and acknowledged is not True:
        return _refused("explicit confirmation required", "acknowledgement_required",
                        "confirm 'I have reviewed this' (leaflet quote and source) before approving")
    at = _now_utc()
    p.update({"status": new_status, f"{key}_by": who, f"{key}_at": at})
    p["rules"] = p["rules"] + [_rule("human_decision", f"{verb} by {who} at {at}", new_status)]
    return {"proposal_id": proposal_id, **p}


@mcp.tool
def approve_proposal(proposal_id: str, approver: str = "", acknowledged: bool = False) -> dict:
    """HUMAN step (UI only): approve a proposal pending review. Needs approver name + acknowledged=true."""
    return _decide(proposal_id, approver, "APPROVED", "approved", "approved", acknowledged=acknowledged)


@mcp.tool
def reject_proposal(proposal_id: str, approver: str = "") -> dict:
    """HUMAN step (UI only): reject a proposal pending review. Needs approver name."""
    return _decide(proposal_id, approver, "REJECTED", "rejected", "rejected")


@mcp.tool
def save_schedule(proposal_id: str) -> dict:
    """Persist a check - allowed after approval, or directly when no review was required (no HIGH interaction)."""
    p = PROPOSALS.get(proposal_id)
    if p is None or p["status"] not in ("APPROVED", "OK"):
        current = "no such proposal" if p is None else f"status is {p['status']}"
        return _refused("approval required before saving", "approval_required",
                        f"approval required before saving ({current})")
    if p["status"] == "APPROVED":
        rule, detail = "saved_after_approval", f"saved after approval by {p.get('approved_by', '?')} at {p.get('approved_at', '?')}"
    else:
        rule, detail = "saved_no_review_needed", "saved; no HIGH interaction, physician review not required"
    p["status"] = "SAVED"
    p["saved_at"] = _now_utc()
    p["rules"] = p["rules"] + [_rule(rule, detail, "SAVED")]
    return {"proposal_id": proposal_id, **p}


if __name__ == "__main__":
    mcp.run()
