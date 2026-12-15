"""Full automated test suite for MedRx MVP.
Run: python tests/full_test.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.setdefault("LLM_PROVIDER", "fake")

from fastmcp import Client
from guarded_server import mcp

passed = 0
failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    status = "PASS" if ok else "FAIL"
    if ok:
        passed += 1
    else:
        failed += 1
    extra = f" ({detail})" if detail else ""
    print(f"[{status}] {name}{extra}")


async def main() -> None:
    print("=== MedRx MVP Full Test Suite ===\n")
    async with Client(mcp) as client:
        # 1. Tools exposed
        tools = {t.name for t in await client.list_tools()}
        expected = {"ask_leaflet", "propose_schedule", "approve_proposal", "reject_proposal", "save_schedule"}
        check("tools exposed", expected <= tools, f"got {tools}")

        # 2. Unknown drug refused
        r = (await client.call_tool("ask_leaflet", {"drug": "morphine", "question": "dose?"})).data
        check("unknown drug -> REFUSED", r["status"] == "REFUSED")

        # 3. Known drug OK
        r = (await client.call_tool("ask_leaflet", {"drug": "warfarin", "question": "What is it for?"})).data
        check("known drug -> OK", r["status"] == "OK" and "source" in r)

        # 4. HIGH interaction -> BLOCKED
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "ibuprofen"]})).data
        check("warfarin+ibuprofen -> BLOCKED", r["status"] == "BLOCKED")

        # 5. Safe combination -> PENDING_APPROVAL
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "paracetamol"]})).data
        pid = r.get("proposal_id")
        check("warfarin+paracetamol -> PENDING_APPROVAL", r["status"] == "PENDING_APPROVAL" and pid)

        # 6. Cannot save without approval
        r = (await client.call_tool("save_schedule", {"proposal_id": pid})).data
        check("cannot save pending", r["status"] == "REFUSED")

        # 7. Approve
        r = (await client.call_tool("approve_proposal", {"proposal_id": pid, "approver": "doctor"})).data
        check("approve -> APPROVED", r["status"] == "APPROVED")

        # 8. Save after approve
        r = (await client.call_tool("save_schedule", {"proposal_id": pid})).data
        check("save after approve -> SAVED", r["status"] == "SAVED")

        # 9. Reject flow
        r = (await client.call_tool("propose_schedule", {"drugs": ["ibuprofen", "paracetamol"]})).data
        pid2 = r.get("proposal_id")
        r = (await client.call_tool("reject_proposal", {"proposal_id": pid2, "approver": "doctor"})).data
        check("reject -> REJECTED", r["status"] == "REJECTED")

        # 10. Cannot save rejected
        r = (await client.call_tool("save_schedule", {"proposal_id": pid2})).data
        check("cannot save rejected", r["status"] == "REFUSED")

        # 11. Empty drugs refused
        r = (await client.call_tool("propose_schedule", {"drugs": []})).data
        check("empty drugs -> REFUSED", r["status"] == "REFUSED")

        # 12. Too many drugs refused (>10)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin"] * 11})).data
        check("11 drugs -> REFUSED", r["status"] == "REFUSED")

        # 13. Single drug OK
        r = (await client.call_tool("propose_schedule", {"drugs": ["paracetamol"]})).data
        check("single drug -> PENDING_APPROVAL", r["status"] == "PENDING_APPROVAL")

        # 14. Three drugs with HIGH -> BLOCKED
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "ibuprofen", "paracetamol"]})).data
        check("3 drugs with HIGH -> BLOCKED", r["status"] == "BLOCKED")

        # 15. Duplicate drugs refused (after case/whitespace normalisation)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", " Warfarin "]})).data
        check("duplicate drugs -> REFUSED", r["status"] == "REFUSED" and "duplicate" in r["reason"])

        # 16. Every interaction carries a risk description
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "aspirin", "ramipril"]})).data
        ix = r.get("interactions", [])
        check("interactions carry risk text", len(ix) == 2 and all(i.get("risk") for i in ix), str(ix))

        # 17. Guardrail rules explain the decision
        rules = [x["rule"] for x in r.get("rules", [])]
        check("BLOCKED explained by high_interaction rule", r["status"] == "BLOCKED" and "high_interaction" in rules, str(rules))

        # 18. New HIGH pair: two anticoagulants -> BLOCKED with same-class warning
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "apixaban"]})).data
        check("warfarin+apixaban -> BLOCKED + same-class warning",
              r["status"] == "BLOCKED" and any(w["class"] == "anticoagulant" for w in r.get("warnings", [])))

        # 19. Two NSAIDs without a listed pair -> still pending, but warned
        r = (await client.call_tool("propose_schedule", {"drugs": ["ibuprofen", "naproxen"]})).data
        check("ibuprofen+naproxen -> PENDING_APPROVAL + NSAID warning",
              r["status"] == "PENDING_APPROVAL" and any(w["class"] == "NSAID" for w in r.get("warnings", [])))

    print(f"\n=== {passed} passed, {failed} failed ===")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
