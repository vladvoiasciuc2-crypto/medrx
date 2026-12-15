# MedRx – Doctor version

Teaching prototype for checking drug-drug interactions (Version D). Not medical advice.

## Lab 3 – Design

- [UML diagrams](docs/uml/README.md)
- [Risk register](docs/risk/risk-register.md)
- [SWOT](docs/swot/swot-version-D.md)
- [Design Document](docs/design/design-document.md)
- [ADRs](docs/adr/)
- [Guarded server exercises](docs/guarded-server/)

## Lab 4 - Documents

- [Personas](docs/lab4/personas.md)
- [Persona -> requirements traceability](docs/lab4/persona-requirements-traceability.md)
- [AI review of the personas](docs/lab4/ai-review-of-personas.md)

## Lab 4 – MVP

### Setup

```bash
git clone https://github.com/vladvoiasciuc2-crypto/medrx.git
cd medrx
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/Mac
pip install fastmcp requests
```

### Run the web UI

```bash
# Set API key (PowerShell)
$env:GEMINI_API_KEY = "your-key-here"

python web_server.py
```

Open http://127.0.0.1:8765 in a browser.

### Run offline (no API key)

```bash
$env:LLM_PROVIDER = "fake"
python web_server.py
```

### Environment variables

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | `fake` for offline, or unset for Gemini |
| `FAKE_LLM_FAILURES` | Number of 429s to simulate (fake mode) |
| `GEMINI_API_KEY` | Required when not using fake |
| `GEMINI_MODEL` | Optional, default `gemini-3.5-flash-lite` |

### Run tests

```bash
python tests/smoke_test_mvp.py
python tests/full_test.py
```

### Dataset

32 common medications including:
- Analgesics: ibuprofen, paracetamol, aspirin, naproxen, diclofenac
- Anticoagulants: warfarin, rivaroxaban, apixaban
- Cardiovascular: amlodipine, simvastatin, atorvastatin, ramipril, losartan, bisoprolol, furosemide, digoxin
- Diabetes: metformin, gliclazide, sitagliptin
- Antibiotics: amoxicillin, clarithromycin, ciprofloxacin
- Others: omeprazole, prednisolone, levothyroxine, codeine, tramadol

51 interaction pairs (17 HIGH, 30 MODERATE, 4 LOW), each with a short risk description:
- HIGH: NSAIDs + anticoagulants, anticoagulant + anticoagulant, clarithromycin + statins
- MODERATE: NSAIDs + ACE inhibitors/ARBs/diuretics, ibuprofen+aspirin, statins+amlodipine,
  ACE inhibitors+diuretics, clarithromycin/prednisolone + warfarin, codeine+tramadol
- LOW: PPIs + warfarin

Aspirin is classed as an NSAID in the dataset, so it is included in the NSAID rules.

### Features

- Autocomplete for drug entry (drug list loaded from `GET /drugs`, built-in list as fallback)
- Risk description next to every interacting pair
- Leaflet quote for every interaction (FR-03, NFR-02): severity + a short quote with section and source, stored in the dataset (never written by the LLM) and checked word for word against its leaflet section at startup. The section texts in `src/leaflets.py` are FICTIONAL teaching text built from the toy dataset, not official leaflet text, and the UI labels them so.
- Result per interaction (FR-04): a one-sentence summary from a fixed template, a short paragraph that is the verbatim quote, and "View full leaflet section" to open the whole section. No LLM call is used for any of it.
- "Guardrails applied" panel showing which rule decided each result
- Duplicate drugs refused; same-class warning for 2+ NSAIDs or 2+ anticoagulants
- History with search; click a history item to restore a proposal
- CSV export of activity log
- Demo: see [Demo](#demo) below (step-by-step CLI and web UI, both with a presenter-controlled mode)
- Review gate (FR-09, ADR-0002): only a check with a HIGH interaction is `PENDING_APPROVAL`; Approve needs an approver name and the "I have reviewed this" confirmation, Reject needs a name; who and when are recorded. A check without HIGH is `OK` and can be saved directly.

### Demo

Presenting? Everything runs offline (`LLM_PROVIDER=fake`), on toy data. All leaflet text is **fictional teaching text**, and the UI/CLI say so.

**1. Step-by-step CLI** (you press Enter for the next step)

```
LLM_PROVIDER=fake python demo_cli.py --demo
```

Enter = next step, `q` + Enter = quit. Add `--auto` to run all steps without waiting. Each step prints what it shows, the command it runs and a `[OK]` line for the expected result (13 checks in total):

| Step | What it shows |
|------|---------------|
| 1 | warfarin + aspirin is HIGH -> `PENDING_APPROVAL` (not blocked) with a one-sentence summary, the verbatim leaflet quote and its source |
| 2 | "View full leaflet section": the whole section, containing the quote word for word |
| 3 | Quotes cannot be invented: the same quote with one word changed fails the verbatim check |
| 4 | Saving before the physician decides is refused |
| 5 | Approving without a name, or without "I have reviewed this", is refused by the backend |
| 6 | Name + confirmation -> `APPROVED` (who and when recorded) -> `SAVED` |
| 7 | Reject a HIGH check (`REJECTED`, who and when); it can then never be saved or approved |
| 8 | No HIGH interaction (simvastatin + amlodipine) -> `OK`, no review needed, saved directly |
| 9 | Unknown drug, duplicate drug and more than 10 drugs are refused |
| 10 | Leaflet question (known drug OK with source, unknown drug refused) |

Sample output (step 1):

```
 STEP 1/10  A HIGH interaction waits for the physician (it is not blocked)
  $ check warfarin aspirin
  Status: PENDING_APPROVAL   (physician review REQUIRED)   ref 3a53500f
  - HIGH interaction between aspirin and warfarin: bleeding risk.
      quote  : "Taking warfarin with aspirin: bleeding risk."
      source : drug://warfarin/leaflet#interactions  [Interactions with other medicines]
      check  : word for word in the leaflet section = True  (fictional teaching text, not an official leaflet)
  [OK] status is PENDING_APPROVAL and physician review is required
```

Free mode: `python demo_cli.py` then `check <drugs>`, `approve <id> <your name>` (shows the HIGH quote/source, asks for "yes"), `reject <id> <your name>`, `save <id>`, `ask <drug> <question>`.

**2. Web UI demo** (start `LLM_PROVIDER=fake python web_server.py`, open http://127.0.0.1:8765, buttons at the bottom of the left sidebar)

- **Step by step**: a panel opens with the 6 steps. Press **Next** (or the **→** key) to run each step; nothing happens until you do. Each step shows a short note on what it demonstrates. **Stop** ends it.
- **Run demo**: the same 6 steps, automatically, with short pauses.

The steps use the real UI and real server requests: (1) HIGH check -> `PENDING_APPROVAL` with summary, verbatim quote, source and the open "View full leaflet section"; (2) non-HIGH check -> `OK`, saved directly is possible; (3) leaflet question; (4) restore the HIGH check from the Activity Log (still pending); (5) approve without confirmation -> refused; (6) name + "I have reviewed this" -> `APPROVED` with who/when -> `SAVED`. Your own entries are restored when the demo ends.

### HTTP API (web_server.py)

| Method | Path | Body |
|--------|------|------|
| GET | `/drugs` | - |
| GET | `/proposal/<id>` | - (404 if unknown) |
| POST | `/propose` | `{"drugs": [...]}` |
| POST | `/ask` | `{"drug": "...", "question": "..."}` |
| POST | `/approve` | `{"proposal_id": "...", "approver": "Dr. Name", "acknowledged": true}` |
| POST | `/reject` | `{"proposal_id": "...", "approver": "Dr. Name"}` |
| POST | `/save` | `{"proposal_id": "..."}` |

Bad requests get a JSON error (`{"status": "ERROR", "error": ...}`): 400 for malformed JSON,
missing fields or invalid types, 404 for unknown routes.

### Integration status

| Component | Status |
|-----------|--------|
| MCP tools | Real |
| Leaflet store | Real (32 drugs) |
| LLM adapter | Real (fake + Gemini) |
| Approval gate | Real |
| Web UI | Real |
| History export | Real |
| Groq fallback | Stub |
