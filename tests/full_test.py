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

        # 4. HIGH interaction -> PENDING_APPROVAL (physician review, FR-09; no BLOCKED in the doctor version)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "ibuprofen"]})).data
        hid = r.get("proposal_id")
        check("warfarin+ibuprofen -> PENDING_APPROVAL (review required)",
              r["status"] == "PENDING_APPROVAL" and r.get("review_required") is True and hid)

        # 5. No HIGH interaction -> OK, no physician review required
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "paracetamol"]})).data
        pid = r.get("proposal_id")
        check("warfarin+paracetamol -> OK (no review required)",
              r["status"] == "OK" and r.get("review_required") is False and pid)

        # 6. Cannot save a HIGH proposal that is still pending review
        r = (await client.call_tool("save_schedule", {"proposal_id": hid})).data
        check("cannot save HIGH pending review", r["status"] == "REFUSED")

        # 7. Approval rules: name AND explicit acknowledgement required; who and when recorded
        r = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "  ", "acknowledged": True})).data
        check("approve with blank approver -> REFUSED", r["status"] == "REFUSED"
              and r["rules"][0]["rule"] == "approver_required")
        r = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "Dr. Test"})).data
        check("approve without acknowledgement -> REFUSED", r["status"] == "REFUSED"
              and r["rules"][0]["rule"] == "acknowledgement_required")
        r = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "Dr. Test", "acknowledged": False})).data
        check("approve with acknowledged=false -> REFUSED", r["status"] == "REFUSED")
        r = (await client.call_tool("get_proposal", {"proposal_id": hid})).data
        check("refused approval leaves proposal pending", r["status"] == "PENDING_APPROVAL")
        r = (await client.call_tool("approve_proposal", {"proposal_id": hid, "approver": "Dr. Test", "acknowledged": True})).data
        check("approve with name + acknowledgement -> APPROVED, who and when recorded",
              r["status"] == "APPROVED" and r.get("approved_by") == "Dr. Test" and bool(r.get("approved_at")))

        # 8. Save after approve
        r = (await client.call_tool("save_schedule", {"proposal_id": hid})).data
        check("save after approve -> SAVED", r["status"] == "SAVED")

        # 9. Reject flow (HIGH proposal): name required, who and when recorded
        r = (await client.call_tool("propose_schedule", {"drugs": ["clarithromycin", "simvastatin"]})).data
        pid2 = r.get("proposal_id")
        r = (await client.call_tool("reject_proposal", {"proposal_id": pid2, "approver": ""})).data
        check("reject without approver -> REFUSED", r["status"] == "REFUSED")
        r = (await client.call_tool("reject_proposal", {"proposal_id": pid2, "approver": "Dr. Test"})).data
        check("reject -> REJECTED, who and when recorded",
              r["status"] == "REJECTED" and r.get("rejected_by") == "Dr. Test" and bool(r.get("rejected_at")))

        # 10. Cannot save or approve a rejected proposal
        r = (await client.call_tool("save_schedule", {"proposal_id": pid2})).data
        check("cannot save rejected", r["status"] == "REFUSED")
        r = (await client.call_tool("approve_proposal", {"proposal_id": pid2, "approver": "Dr. Test", "acknowledged": True})).data
        check("cannot approve rejected", r["status"] == "REFUSED")

        # 10b. A proposal without HIGH needs no review: it cannot be approved, and it can be saved directly
        r = (await client.call_tool("approve_proposal", {"proposal_id": pid, "approver": "Dr. Test", "acknowledged": True})).data
        check("OK proposal is not pending review (approve refused)", r["status"] == "REFUSED"
              and r["rules"][0]["rule"] == "not_pending")
        r = (await client.call_tool("save_schedule", {"proposal_id": pid})).data
        check("OK proposal saved directly -> SAVED", r["status"] == "SAVED")

        # 11. Empty drugs refused
        r = (await client.call_tool("propose_schedule", {"drugs": []})).data
        check("empty drugs -> REFUSED", r["status"] == "REFUSED")

        # 12. Too many drugs refused (>10)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin"] * 11})).data
        check("11 drugs -> REFUSED", r["status"] == "REFUSED")

        # 13. Single drug -> OK
        r = (await client.call_tool("propose_schedule", {"drugs": ["paracetamol"]})).data
        check("single drug -> OK", r["status"] == "OK")

        # 14. Three drugs with HIGH -> PENDING_APPROVAL
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "ibuprofen", "paracetamol"]})).data
        check("3 drugs with HIGH -> PENDING_APPROVAL", r["status"] == "PENDING_APPROVAL")

        # 15. Duplicate drugs refused (after case/whitespace normalisation)
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", " Warfarin "]})).data
        check("duplicate drugs -> REFUSED", r["status"] == "REFUSED" and "duplicate" in r["reason"])

        # 16. Every interaction carries a risk description
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "aspirin", "ramipril"]})).data
        ix = r.get("interactions", [])
        check("interactions carry risk text", len(ix) == 2 and all(i.get("risk") for i in ix), str(ix))

        # 17. Guardrail rules explain the decision
        rules = [x["rule"] for x in r.get("rules", [])]
        check("PENDING_APPROVAL explained by high_interaction rule",
              r["status"] == "PENDING_APPROVAL" and "high_interaction" in rules, str(rules))

        # 18. HIGH pair: two anticoagulants -> PENDING_APPROVAL with same-class warning
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "apixaban"]})).data
        check("warfarin+apixaban -> PENDING_APPROVAL + same-class warning",
              r["status"] == "PENDING_APPROVAL" and any(w["class"] == "anticoagulant" for w in r.get("warnings", [])))

        # 19. Two NSAIDs without a listed pair -> OK (no review), but warned
        r = (await client.call_tool("propose_schedule", {"drugs": ["ibuprofen", "naproxen"]})).data
        check("ibuprofen+naproxen -> OK + NSAID warning",
              r["status"] == "OK" and any(w["class"] == "NSAID" for w in r.get("warnings", [])))

        # 20. FR-03 / NFR-02: every interaction carries a stored leaflet quote, section and source, word for word
        r = (await client.call_tool("propose_schedule", {"drugs": ["warfarin", "aspirin", "ramipril"]})).data
        ix = r.get("interactions", [])
        check("interactions carry quote + section + source",
              len(ix) == 2 and all(i.get("quote") and i.get("section") and i.get("source", "").startswith("drug://") for i in ix), str(ix)[:300])
        check("each quote appears word for word in its leaflet section",
              all(i["quote_verified"] is True and i["quote"] in i["section_text"] for i in ix))
        check("quotes and sections are labelled fictional", all(i.get("fictional") is True and i.get("fictional_notice") for i in ix))

        # 20b. FR-04: one-sentence template summary; the short paragraph is the verbatim quote; full section available
        hx = next(i for i in ix if i["level"] == "HIGH")
        check("summary is one template sentence", hx.get("summary") == "HIGH interaction between aspirin and warfarin: bleeding risk."
              and all(i["summary"].count(". ") == 0 and i["summary"].endswith(".") for i in ix), str([i.get("summary") for i in ix]))
        check("full leaflet section available and contains the quote",
              all(len(i["section_text"]) > len(i["quote"]) and i["quote"] in i["section_text"] for i in ix))

    # 21. A quote altered by one word fails the verbatim check, and the startup dataset check rejects it
    import guarded_server as gs
    a, b, level, risk, leaflet_drug, quote = gs._INTERACTION_DATA[0]
    altered = quote.replace("bleeding", "bruising", 1)
    check("altered quote (one word) is not verbatim",
          altered != quote and not gs.quote_is_verbatim(altered, gs.leaflet_section(leaflet_drug)))
    original = gs._INTERACTION_DATA[0]
    gs._INTERACTION_DATA[0] = (a, b, level, risk, leaflet_drug, altered)
    try:
        gs._check_dataset()
        rejected = False
    except AssertionError:
        rejected = True
    finally:
        gs._INTERACTION_DATA[0] = original
    check("startup dataset check rejects an altered quote", rejected)
    check("every stored quote passes the startup check", gs._check_dataset() is None)
    check("every interaction pair has a verbatim quote",
          all(gs.quote_is_verbatim(q, gs.leaflet_section(d)) for _, _, _, _, d, q in gs._INTERACTION_DATA))

    print(f"\n=== {passed} passed, {failed} failed ===")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
