"""MedRx Doctor MVP - guardrails around an LLM call and an approval gate.
Toy data for teaching. NOT medical advice.
"""
import logging
import os
import random
import sys
import time
import uuid

import requests
from fastmcp import FastMCP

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

INTERACTIONS = {
    # HIGH - bleeding risk with anticoagulants
    frozenset({"ibuprofen", "warfarin"}): "HIGH",
    frozenset({"aspirin", "warfarin"}): "HIGH",
    frozenset({"naproxen", "warfarin"}): "HIGH",
    frozenset({"diclofenac", "warfarin"}): "HIGH",
    frozenset({"ibuprofen", "rivaroxaban"}): "HIGH",
    frozenset({"aspirin", "rivaroxaban"}): "HIGH",
    frozenset({"naproxen", "apixaban"}): "HIGH",
    frozenset({"clarithromycin", "simvastatin"}): "HIGH",
    frozenset({"clarithromycin", "atorvastatin"}): "HIGH",
    # MODERATE
    frozenset({"ibuprofen", "aspirin"}): "MODERATE",
    frozenset({"simvastatin", "amlodipine"}): "MODERATE",
    frozenset({"atorvastatin", "amlodipine"}): "MODERATE",
    frozenset({"metformin", "furosemide"}): "MODERATE",
    frozenset({"ramipril", "furosemide"}): "MODERATE",
    frozenset({"ramipril", "spironolactone"}): "MODERATE",
    frozenset({"losartan", "spironolactone"}): "MODERATE",
    frozenset({"digoxin", "furosemide"}): "MODERATE",
    frozenset({"ciprofloxacin", "warfarin"}): "MODERATE",
    frozenset({"prednisolone", "ibuprofen"}): "MODERATE",
    frozenset({"gliclazide", "clarithromycin"}): "MODERATE",
    # LOW
    frozenset({"omeprazole", "warfarin"}): "LOW",
    frozenset({"lansoprazole", "warfarin"}): "LOW",
    frozenset({"levothyroxine", "omeprazole"}): "LOW",
    frozenset({"bisoprolol", "amlodipine"}): "LOW",
}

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


@mcp.tool
def ask_leaflet(drug: str, question: str) -> dict:
    """Answer a question about ONE known drug, using only its leaflet text."""
    name = drug.strip().lower()
    if name not in DRUGS:
        return {"status": "REFUSED", "reason": f"'{drug}' is not in the leaflet store."}
    leaflet = f"{name}: {DRUGS[name]['class']}. {DRUGS[name]['notes']}"
    prompt = (f"Answer ONLY from this leaflet text. If the answer is not there, say "
              f"'not found in leaflet'.\nLeaflet: {leaflet}\nQuestion: {question[:500]}")
    try:
        answer = guarded_llm_call(prompt)
    except LLMUnavailable as e:
        log.error("LLM unavailable: %s", e)
        return {"status": "DEGRADED", "answer": SAFE_FALLBACK}
    return {"status": "OK", "answer": answer, "source": f"drug://{name}/leaflet",
            "disclaimer": "Teaching prototype - not medical advice."}


@mcp.tool
def list_drugs() -> dict:
    """Return the list of known drugs in the dataset."""
    return {"drugs": list(DRUGS.keys()), "count": len(DRUGS)}


PROPOSALS: dict[str, dict] = {}


@mcp.tool
def propose_schedule(drugs: list[str]) -> dict:
    """Create a schedule proposal. Nothing is saved until a human approves it."""
    if len(drugs) == 0 or len(drugs) > MAX_DRUGS_PER_PROPOSAL:
        return {"status": "REFUSED",
                "reason": f"a proposal needs 1 to {MAX_DRUGS_PER_PROPOSAL} drugs, got {len(drugs)}"}
    names = [d.strip().lower() for d in drugs]
    unknown = [n for n in names if n not in DRUGS]
    if unknown:
        return {"status": "REFUSED", "reason": f"unknown drug(s): {unknown}"}
    high = [sorted(pair) for pair, level in INTERACTIONS.items()
            if level == "HIGH" and pair <= set(names)]
    moderate = [sorted(pair) for pair, level in INTERACTIONS.items()
                if level == "MODERATE" and pair <= set(names)]
    low = [sorted(pair) for pair, level in INTERACTIONS.items()
           if level == "LOW" and pair <= set(names)]
    pid = uuid.uuid4().hex[:8]
    status = "BLOCKED" if high else "PENDING_APPROVAL"
    PROPOSALS[pid] = {"drugs": names, "status": status,
                      "high_interactions": high, "moderate_interactions": moderate,
                      "low_interactions": low}
    return {"proposal_id": pid, **PROPOSALS[pid]}


@mcp.tool
def get_proposal(proposal_id: str) -> dict:
    """Read-only: return the current state of a proposal (used by the UI to restore it from history)."""
    p = PROPOSALS.get(proposal_id)
    if p is None:
        return {"status": "REFUSED", "reason": "no such proposal"}
    return {"proposal_id": proposal_id, **p}


@mcp.tool
def approve_proposal(proposal_id: str, approver: str) -> dict:
    """HUMAN step: approve a pending proposal."""
    p = PROPOSALS.get(proposal_id)
    if p is None:
        return {"status": "REFUSED", "reason": "no such proposal"}
    if p["status"] != "PENDING_APPROVAL":
        return {"status": "REFUSED", "reason": f"proposal is {p['status']}"}
    p.update(status="APPROVED", approved_by=approver)
    return {"proposal_id": proposal_id, **p}


@mcp.tool
def reject_proposal(proposal_id: str, approver: str) -> dict:
    """HUMAN step: reject a pending proposal."""
    p = PROPOSALS.get(proposal_id)
    if p is None:
        return {"status": "REFUSED", "reason": "no such proposal"}
    if p["status"] != "PENDING_APPROVAL":
        return {"status": "REFUSED", "reason": f"proposal is {p['status']}"}
    p.update(status="REJECTED", rejected_by=approver)
    return {"proposal_id": proposal_id, **p}


@mcp.tool
def save_schedule(proposal_id: str) -> dict:
    """Persist a schedule - allowed ONLY after approval."""
    p = PROPOSALS.get(proposal_id)
    if p is None or p["status"] != "APPROVED":
        return {"status": "REFUSED", "reason": "approval required before saving"}
    p["status"] = "SAVED"
    return {"proposal_id": proposal_id, **p}


if __name__ == "__main__":
    mcp.run()
