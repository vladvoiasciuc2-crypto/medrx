"""Lab 4 - end-to-end smoke test of the MedRx Doctor MVP (toy data, NOT medical advice).
Runs the server in memory through a real MCP client. Usage: python tests/smoke_test_mvp.py"""
import asyncio
import os
import sys

# Ensure src/ is importable when running from repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

os.environ.setdefault("LLM_PROVIDER", "fake")
os.environ.setdefault("FAKE_LLM_FAILURES", "0")

from fastmcp import Client
from guarded_server import mcp

CHECKS: list[tuple[str, bool]] = []


def check(name: str, condition: bool) -> None:
    CHECKS.append((name, condition))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}")


async def main() -> None:
    async with Client(mcp) as client:
        tools = {t.name for t in await client.list_tools()}
        check("server exposes MVP tools",
              {"ask_leaflet", "propose_schedule", "save_schedule", "approve_proposal"} <= tools)

        # HIGH interaction -> PENDING_APPROVAL (physician review, FR-09); cannot save without approval
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "ibuprofen"]})).data
        check("HIGH interaction -> PENDING_APPROVAL", r["status"] == "PENDING_APPROVAL")
        hx = r["interactions"][0]
        check("HIGH interaction carries a verbatim leaflet quote + source",
              hx["quote_verified"] and hx["quote"] in hx["section_text"] and hx["source"])
        hid = r["proposal_id"]
        saved = (await client.call_tool("save_schedule", {"proposal_id": hid})).data
        check("cannot save HIGH without approval", saved["status"] == "REFUSED")
        ok = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "Dr. Test"})).data
        check("approve without explicit acknowledgement -> REFUSED", ok["status"] == "REFUSED")
        ok = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "Dr. Test", "acknowledged": True})).data
        check("approve with name + acknowledgement -> APPROVED", ok["status"] == "APPROVED" and ok.get("approved_at"))

        # No HIGH interaction -> OK (no physician review required)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "paracetamol"]})).data
        check("safe combination -> OK (no review required)", r["status"] == "OK")

        # Known drug -> OK with source
        r = (await client.call_tool("ask_leaflet", {"drug": "warfarin", "question": "What is it for?"})).data
        check("known drug -> OK with source", r["status"] == "OK" and "source" in r)

        # Unknown drug -> REFUSED (GR-01)
        r = (await client.call_tool("ask_leaflet", {"drug": "morphine", "question": "Dose?"})).data
        check("unknown drug -> REFUSED", r["status"] == "REFUSED")

    failed = [name for name, ok in CHECKS if not ok]
    print(f"\n{len(CHECKS) - len(failed)}/{len(CHECKS)} checks passed")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    asyncio.run(main())
