# Persona -> requirements traceability

Lab 4. Requirement IDs follow the Product Technical Specification v1.2 (draft); guardrails and risks follow the design document and the risk register.

| Persona | Design implication | Requirement / guardrail | Source |
| --- | --- | --- | --- |
| Radu | Check the whole drug list | FR-02 | INT-1 (answer 3) |
| Radu | Severity and leaflet quote on every result | FR-03, NFR-02; GR-05 | INT-1 (answers 6, 15) |
| Radu | Summary first, full section on demand | FR-04 | INT-1 (answer 4) |
| Radu | "Not found" instead of invention | FR-05, NFR-03; GR-01, GR-06 | INT-1 (answer 8) |
| Radu | Result in under 10 s | NFR-01 (FR-08); GR-02, GR-03, GR-09 | INT-1 (answer 13) |
| Radu | Explicit review step for HIGH results | FR-09, FR-10; GR-10 | INT-1 (answer 7) |
| Ana | Usable on phone and tablet | NFR-04 | INT-1 (answer 12, A) |
| Ana | Alert and severity first, details on demand | FR-03, FR-04 | INT-1 (answers 11, 15, A) |
| Negative | No dosing or instruction wording; disclaimer | FR-11; GR-12, GR-07; R-12 | INT-1 (answer 10); assumption |
| Negative | Quote and source next to the approve button; approver recorded | FR-09; GR-10; R-13 | assumption |

## New requirements

None are needed: every design implication maps to an existing FR/NFR/GR, so there is no new specification v1.2 change-log entry for this lab. Two points have no requirement of their own: keeping "not found" answers rare (the tension with INT-1, answer 8), and alert fatigue (INT-1, answer 5, which is only in the open questions of the specification). They are candidates for a later specification version, not decisions.
