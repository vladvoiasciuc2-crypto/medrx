# MedRx – Doctor version

Teaching prototype for checking drug-drug interactions (Version D). Not medical advice.

## Lab 3 – Design

- [UML diagrams](docs/uml/README.md)
- [Risk register](docs/risk/risk-register.md)
- [SWOT](docs/swot/swot-version-D.md)
- [Design Document](docs/design/design-document.md)
- [ADRs](docs/adr/)
- [Guarded server exercises](docs/guarded-server/)

## Lab 4 – MVP (walking skeleton)

### Run the server (stdio)

```bash
cd src
python guarded_server.py
```

### Environment variables (names only — never commit values)

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | `fake` (offline, no key) or unset for Gemini |
| `FAKE_LLM_FAILURES` | Number of 429s to simulate (fake mode) |
| `GEMINI_API_KEY` | Required only when `LLM_PROVIDER` is not `fake` |
| `GEMINI_MODEL` | Optional, default `gemini-flash-latest` |

### Run the smoke test

From the repository root:

```bash
pip install fastmcp requests
python tests/smoke_test_mvp.py
```

Expected: all checks PASS.

### Integration status (MVP path)

| Component | Status | Notes |
|-----------|--------|-------|
| MCP tools (ask_leaflet, propose_schedule, approve/reject, save) | Real | Lab 3 server |
| Leaflet store (toy data) | Real | 3 drugs |
| LLM adapter (fake + Gemini) | Real | Circuit breaker + retry |
| Approval gate | Real | HIGH → BLOCKED in lab server; Spec FR-09 is approval |
| UI | Stub | CLI / MCP Inspector for demo |
| Groq fallback | Stub | Not implemented |

**Commit:** this is the current `main` (mvp-rc candidate).
