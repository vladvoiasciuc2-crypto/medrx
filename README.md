# MedRx – Doctor version

Teaching prototype for checking drug-drug interactions (Version D). Not medical advice.

## Lab 3 – Design

- [UML diagrams](docs/uml/README.md)
- [Risk register](docs/risk/risk-register.md)
- [SWOT](docs/swot/swot-version-D.md)
- [Design Document](docs/design/design-document.md)
- [ADRs](docs/adr/)
- [Guarded server exercises](docs/guarded-server/)

## Lab 4 – MVP

### Web UI (recommended for presentation)

```bash
python web_server.py
```

Open http://127.0.0.1:8765 in a browser.

### CLI demo (alternative)

```bash
python demo_cli.py
```

### Environment variables (names only — never commit values)

| Variable | Purpose |
|----------|---------|
| `LLM_PROVIDER` | `fake` (offline, no key) or unset for Gemini |
| `FAKE_LLM_FAILURES` | Number of 429s to simulate (fake mode) |
| `GEMINI_API_KEY` | Required only when `LLM_PROVIDER` is not `fake` |
| `GEMINI_MODEL` | Optional, default `gemini-flash-latest` |

### Run the smoke test

```bash
pip install fastmcp requests
python tests/smoke_test_mvp.py
```

### Integration status (MVP path)

| Component | Status | Notes |
|-----------|--------|-------|
| MCP tools | Real | |
| Leaflet store | Real | 3 drugs |
| LLM adapter | Real | fake + Gemini |
| Approval gate | Real | |
| UI | Real (web) | `web_server.py` + `web/index.html` |
| Groq fallback | Stub | Not implemented |
