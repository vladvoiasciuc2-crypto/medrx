# Personas - MedRx version D (physician)

Lab 4 - v0.1

## Basis and limits

The personas are built from the raw answers of the interview form (two classmates from another team who role-played a physician) and from the cleaned notes. Answers are cited as INT-1 (answer n), where n is the question number. Without a letter they come from respondent B; respondent A is marked "A". No real physician was interviewed, so these are proto-personas, partly based on interview data, and must be validated with a real physician. Names are fictional. Claims without a source are marked (assumption).

## 1. Primary persona: Dr. Radu, the time-pressed physician

| Field | Content |
| --- | --- |
| Kind | Primary, proto-persona (partly research-based), respondent B |
| Relevant background | Sees 20-25 patients a day, 10-15 minutes each (INT-1, answer 2). Checks combinations from medical training, the clinic system's alerts and online databases (answer 3). Works as a general practitioner (assumption). |
| Context of use | Mostly an office desktop while writing prescriptions (answer 12). Uses the tool while the patient is still in the room (assumption). |
| Goals | A check in under 5-10 seconds (answer 13). Instant, reliable detection of high-risk combinations with the exact leaflet quote (answer 15). Checks the source and severity before trusting a result (answer 6). |
| Frustrations | Reading long leaflet text for an uncommon combination (answer 4). Alert fatigue from minor warnings (answer 5). An "I don't know" answer forces a manual lookup, and if it happens often he would delete the app (answer 8). A missed interaction is much worse than an unnecessary warning (answer 9). He is legally accountable if a combination causes harm (answer 7). |
| Quote | "Tell me quickly whether this combination is a problem, and show me where the leaflet says so." (written by the team from the notes, not a real quotation) |
| Key scenario | 1. He enters the patient's drugs and a new one. 2. The system checks the list. 3. It reports a HIGH interaction with the severity, a short leaflet quote and the source. 4. He reads the one-sentence summary and opens the full leaflet section. 5. The result stays "pending review". 6. He approves or rejects it; the system records who and when. 7. If he enters an unknown drug, the system says "not found" and invents nothing. |
| Design implications | Interaction check for the whole list (FR-02). Severity and leaflet quote on every result (FR-03, NFR-02). Summary first, full section on demand (FR-04). "Not found" instead of invention (FR-05, NFR-03), while keeping such answers rare, which is a known tension with INT-1 (answer 8). Result in under 10 s (NFR-01). Explicit review step for HIGH results (FR-09). |
| Sources | INT-1 (answers 2-9, 12, 13, 15). The doctor's role and the use during the consultation are assumptions. |

## 2. Secondary persona: Dr. Ana, the physician on the phone

| Field | Content |
| --- | --- |
| Kind | Secondary, proto-persona, respondent A |
| Context of use | Uses a phone quickly between patient consultations (INT-1, answer 12, A). Respondent B uses a phone or tablet only occasionally on rounds (answer 12). |
| Goals | A "quick, clear, and precise alert" about critical interactions is the one thing she wants (answer 15, A). A short, relevant paragraph that highlights the risk (answer 11, A). A check of 30 seconds to one minute is acceptable (answer 13, A). |
| Frustrations | If the app says "I don't know", she searches manually or asks a colleague, a pharmacist or a specialist (answer 8, A). |
| Design implications | Usable on phone and tablet as well as desktop (NFR-04). The alert and its severity visible first, details on demand (FR-04). Her longer acceptable time does not relax NFR-01, which follows the stricter respondent B. |
| Sources | INT-1 (answers 8, 11, 12, 13, 15), respondent A; checked against the raw form answers. Nothing is assumed. |

## 3. Negative persona: the user who treats the output as an order

- **Who and what:** someone who wants the assistant to tell them what to do clinically, such as a dose, or who approves a result without reading it. The interview shows only that the physician finds leaflets unhelpful about "what to do clinically" (INT-1, answer 10). The wish for the tool to give instructions, and approval without reading, are assumptions from the team's risk analysis (assumption; R-12, R-13).
- **Related risks and guardrails:** R-12 and GR-12 (no dosing or instruction wording, disclaimer on every answer); R-13 and GR-10 (quote and source shown next to the approve button, approver recorded).

See also: [traceability](persona-requirements-traceability.md), [AI review of the personas](ai-review-of-personas.md).
