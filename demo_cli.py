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
                print(r)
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
                ack = input("Type 'yes' to confirm 'I have reviewed this' (leaflet quote and source): ").strip().lower() == "yes"
                r = (await client.call_tool("approve_proposal",
                                            {"proposal_id": bits[0], "approver": bits[1], "acknowledged": ack})).data
                print(r)
            elif cmd == "reject":
                bits = rest.split(maxsplit=1)
                if len(bits) < 2:
                    print("Usage: reject <id> <your name>")
                    continue
                r = (await client.call_tool("reject_proposal", {"proposal_id": bits[0], "approver": bits[1]})).data
                print(r)
            elif cmd == "save":
                r = (await client.call_tool("save_schedule", {"proposal_id": rest})).data
                print(r)
            else:
                print("Unknown command. Try: check / ask / approve / reject / save / quit")


if __name__ == "__main__":
    asyncio.run(main())
