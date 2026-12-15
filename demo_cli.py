"""MedRx Doctor MVP – interactive CLI demo (toy data, NOT medical advice).
Usage: python demo_cli.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
os.environ.setdefault("LLM_PROVIDER", "fake")

from fastmcp import Client
from guarded_server import mcp


def show_check(r: dict) -> None:
    """Readable view of a check: status, then per interaction the summary, the verbatim quote and the source."""
    if r.get("status") == "REFUSED":
        print(f"REFUSED: {r.get('reason')}")
        return
    print(f"Status: {r['status']} (physician review {'REQUIRED' if r.get('review_required') else 'not required'}) - ref {r['proposal_id']}")
    for i in r.get("interactions", []):
        print(f"  - {i['summary']}")
        print(f"      quote:   \"{i['quote']}\"")
        print(f"      source:  {i['source']} ({i['section']}) - FICTIONAL teaching text, verbatim check: {i['quote_verified']}")
    for w in r.get("warnings", []):
        print(f"  ! {w['message']}")
    if r["status"] == "PENDING_APPROVAL":
        print("  -> HIGH interaction: approve <id> <your name> (+ confirmation) or reject <id> <your name>")
    elif r["status"] == "OK":
        print("  -> No HIGH interaction: save <id> if you want to keep it")


def show_decision(r: dict) -> None:
    if r.get("status") == "REFUSED":
        print("REFUSED: " + "; ".join(x["detail"] for x in r.get("rules", [])))
        return
    print(f"Status: {r['status']} - ref {r['proposal_id']}")
    for k in ("approved", "rejected"):
        if r.get(f"{k}_by"):
            print(f"  {k} by {r[k + '_by']} at {r[k + '_at']}")


async def main() -> None:
    print("=== MedRx Doctor MVP (teaching prototype, not medical advice) ===")
    print("Commands: check <drug1> <drug2> ... | ask <drug> <question> | approve <id> <name> | reject <id> <name> | save <id> | quit")
    async with Client(mcp) as client:
        while True:
            try:
                line = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not line or line.lower() in ("quit", "exit", "q"):
                break
            parts = line.split(maxsplit=1)
            cmd = parts[0].lower()
            rest = parts[1] if len(parts) > 1 else ""

            if cmd == "check":
                drugs = rest.split()
                if not drugs:
                    print("Usage: check warfarin paracetamol")
                    continue
                r = (await client.call_tool("propose_schedule", {"drugs": drugs})).data
                show_check(r)
            elif cmd == "ask":
                bits = rest.split(maxsplit=1)
                if len(bits) < 2:
                    print("Usage: ask warfarin What is it for?")
                    continue
                r = (await client.call_tool("ask_leaflet", {"drug": bits[0], "question": bits[1]})).data
                print(r)
            elif cmd == "approve":
                bits = rest.split(maxsplit=1)
                if len(bits) < 2:
                    print("Usage: approve <id> <your name>")
                    continue
                cur = (await client.call_tool("get_proposal", {"proposal_id": bits[0]})).data
                for i in cur.get("interactions", []):
                    if i["level"] == "HIGH":
                        print(f"  HIGH: {i['summary']}\n    quote: \"{i['quote']}\"\n    source: {i['source']} (fictional teaching text)")
                ack = input("Type 'yes' to confirm 'I have reviewed this' (leaflet quote and source): ").strip().lower() == "yes"
                r = (await client.call_tool("approve_proposal",
                                            {"proposal_id": bits[0], "approver": bits[1], "acknowledged": ack})).data
                show_decision(r)
            elif cmd == "reject":
                bits = rest.split(maxsplit=1)
                if len(bits) < 2:
                    print("Usage: reject <id> <your name>")
                    continue
                r = (await client.call_tool("reject_proposal", {"proposal_id": bits[0], "approver": bits[1]})).data
                show_decision(r)
            elif cmd == "save":
                r = (await client.call_tool("save_schedule", {"proposal_id": rest})).data
                show_decision(r)
            else:
                print("Unknown command. Try: check / ask / approve / reject / save / quit")


if __name__ == "__main__":
    asyncio.run(main())
