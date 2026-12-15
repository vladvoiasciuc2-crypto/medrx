"""MedRx Doctor MVP - CLI demo (toy data, NOT medical advice).

Two ways to run it (offline: LLM_PROVIDER=fake is the default here):

  python demo_cli.py --demo           guided, STEP BY STEP walkthrough: you press Enter for the next step
  python demo_cli.py --demo --auto    same walkthrough without waiting (for a quick run or a CI log)
  python demo_cli.py                  free interactive mode: check / ask / approve / reject / save

Everything below runs the real MCP server in memory (the same code the web UI calls).
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
os.environ.setdefault("LLM_PROVIDER", "fake")

from fastmcp import Client
import guarded_server
from guarded_server import mcp

# ---- tiny formatting helpers ----------------------------------------------------------
_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


def bold(t): return _c("1", t)
def dim(t): return _c("2", t)
def green(t): return _c("32", t)
def red(t): return _c("31", t)
def yellow(t): return _c("33", t)
def cyan(t): return _c("36", t)


WIDTH = 78
FICTIONAL = "fictional teaching text, not an official leaflet"
STATUS_COLOR = {"PENDING_APPROVAL": yellow, "OK": green, "APPROVED": green, "SAVED": green,
                "REJECTED": red, "REFUSED": red}


def status_label(status: str) -> str:
    return STATUS_COLOR.get(status, bold)(bold(status))


def show_check(r: dict) -> None:
    """Readable view of a check: status, then per interaction the summary, the verbatim quote and the source."""
    if r.get("status") == "REFUSED":
        print(f"  {status_label('REFUSED')}: {r.get('reason')}")
        return
    need = "physician review REQUIRED" if r.get("review_required") else "no physician review needed"
    print(f"  Status: {status_label(r['status'])}   ({need})   ref {r['proposal_id']}")
    for i in r.get("interactions", []):
        print(f"  - {i['summary']}")
        print(f"      quote  : \"{i['quote']}\"")
        print(f"      source : {i['source']}  [{i['section']}]")
        print(f"      check  : word for word in the leaflet section = {i['quote_verified']}  ({FICTIONAL})")
    for w in r.get("warnings", []):
        print(f"  {yellow('!')} {w['message']}")
    if not r.get("interactions"):
        print("  No interaction found in the toy dataset (this is NOT proof that the combination is safe).")


def show_full_section(r: dict, index: int = 0) -> None:
    i = r["interactions"][index]
    print(f"  Full leaflet section: {i['leaflet_drug']} leaflet - {i['section']}  ({FICTIONAL})")
    for line in wrap(i["section_text"], WIDTH - 6):
        print(f"      | {line}")


def wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def show_decision(r: dict) -> None:
    if r.get("status") == "REFUSED":
        print(f"  {status_label('REFUSED')}: " + "; ".join(x["detail"] for x in r.get("rules", [])))
        return
    print(f"  Status: {status_label(r['status'])}   ref {r['proposal_id']}")
    for k in ("approved", "rejected"):
        if r.get(f"{k}_by"):
            print(f"  {k} by {bold(r[k + '_by'])} at {r[k + '_at']}")
    if r.get("saved_at"):
        print(f"  saved at {r['saved_at']}")


def show_high_evidence(cur: dict) -> None:
    """The evidence a physician must see before approving (FR-09): HIGH summary, verbatim quote and source."""
    for i in cur.get("interactions", []):
        if i["level"] == "HIGH":
            print(f"  - {i['summary']}")
            print(f"      quote  : \"{i['quote']}\"")
            print(f"      source : {i['source']}  ({FICTIONAL})")


# ---- guided, step-by-step demo ---------------------------------------------------------
class Demo:
    def __init__(self, client: Client, auto: bool):
        self.client, self.auto = client, auto
        self.n = 0
        self.total = 10
        self.results: list[tuple[str, bool]] = []

    async def call(self, tool: str, args: dict) -> dict:
        return (await self.client.call_tool(tool, args)).data

    def wait(self) -> None:
        """Presenter control: wait for Enter (q + Enter quits). Piped input and --auto never block."""
        if self.auto:
            return
        try:
            ans = input(dim("\n  [Enter] next step   [q] quit > ")).strip().lower()
        except EOFError:
            return
        if ans in ("q", "quit", "exit"):
            print("Demo stopped.")
            raise SystemExit(0)

    def step(self, title: str, say: str) -> None:
        self.n += 1
        print("\n" + cyan("=" * WIDTH))
        print(bold(f" STEP {self.n}/{self.total}  {title}"))
        print(cyan("=" * WIDTH))
        print(f" {say}\n")

    def run(self, command: str) -> None:
        print(f"  {dim('$')} {bold(command)}")

    def action(self, text: str) -> None:
        """A UI action that has no CLI command (shown with an arrow instead of a prompt)."""
        print(f"  {dim('>>')} {bold(text)}")

    def expect(self, label: str, ok: bool) -> None:
        self.results.append((label, bool(ok)))
        print(f"  {green('[OK]') if ok else red('[UNEXPECTED]')} {label}")

    async def main(self) -> None:
        print(bold("=== MedRx Doctor MVP - guided demo (teaching prototype, not medical advice) ==="))
        print("Real server code, in memory. Toy data. Every leaflet text is FICTIONAL teaching text.")
        if not self.auto:
            print(dim("You control the pace: press Enter after each step to continue."))
        self.wait()

        # 1 -------------------------------------------------------------------------------
        self.step("A HIGH interaction waits for the physician (it is not blocked)",
                  "warfarin + aspirin is HIGH (bleeding risk). The result is PENDING_APPROVAL, not BLOCKED,\n"
                  " with a one-sentence summary and the exact leaflet quote with its source.")
        self.run("check warfarin aspirin")
        high = await self.call("propose_schedule", {"drugs": ["warfarin", "aspirin"]})
        show_check(high)
        hid = high["proposal_id"]
        self.expect("status is PENDING_APPROVAL and physician review is required",
                    high["status"] == "PENDING_APPROVAL" and high["review_required"] is True)
        self.expect("summary, verbatim quote and source are present",
                    all(high["interactions"][0].get(k) for k in ("summary", "quote", "source")) and high["interactions"][0]["quote_verified"])
        self.wait()

        # 2 -------------------------------------------------------------------------------
        self.step("Full leaflet section (View full section)",
                  "The quote is a short excerpt; the physician can open the whole leaflet section it comes from.")
        self.action("click 'View full leaflet section' (warfarin + aspirin)")
        show_full_section(high)
        self.expect("the quote appears word for word in this section",
                    high["interactions"][0]["quote"] in high["interactions"][0]["section_text"])
        self.wait()

        # 3 -------------------------------------------------------------------------------
        self.step("Quotes cannot be invented: one changed word is caught",
                  "At startup every stored quote is checked against its leaflet section. We change ONE word\n"
                  " ('bleeding' -> 'bruising') to show the check rejects it.")
        i0 = high["interactions"][0]
        altered = i0["quote"].replace("bleeding", "bruising", 1)
        self.action("startup quote check: original quote vs. the same quote with one word changed")
        print(f"  original: \"{i0['quote']}\"  -> verbatim: {guarded_server.quote_is_verbatim(i0['quote'], i0['section_text'])}")
        print(f"  altered : \"{altered}\"  -> verbatim: {guarded_server.quote_is_verbatim(altered, i0['section_text'])}")
        self.expect("original quote passes, altered quote fails",
                    guarded_server.quote_is_verbatim(i0["quote"], i0["section_text"])
                    and not guarded_server.quote_is_verbatim(altered, i0["section_text"]))
        self.wait()

        # 4 -------------------------------------------------------------------------------
        self.step("Review gate: nothing can be saved before the physician decides",
                  "The HIGH check is still pending. Saving it now must be refused.")
        self.run(f"save {hid}")
        r = await self.call("save_schedule", {"proposal_id": hid})
        show_decision(r)
        self.expect("save is REFUSED while pending review", r["status"] == "REFUSED")
        self.wait()

        # 5 -------------------------------------------------------------------------------
        self.step("Review gate: approving needs a name AND an explicit confirmation",
                  "First without a name, then with a name but without 'I have reviewed this'. Both are refused\n"
                  " by the backend, so the gate cannot be bypassed by a client.")
        self.run(f"approve {hid}   (no name, confirmation = yes)")
        r1 = await self.call("approve_proposal", {"proposal_id": hid, "approver": "  ", "acknowledged": True})
        show_decision(r1)
        self.run(f"approve {hid} Dr. Demo   (confirmation = no)")
        r2 = await self.call("approve_proposal", {"proposal_id": hid, "approver": "Dr. Demo", "acknowledged": False})
        show_decision(r2)
        now = await self.call("get_proposal", {"proposal_id": hid})
        self.expect("both attempts REFUSED and the check is still PENDING_APPROVAL",
                    r1["status"] == "REFUSED" and r2["status"] == "REFUSED" and now["status"] == "PENDING_APPROVAL")
        self.wait()

        # 6 -------------------------------------------------------------------------------
        self.step("Review gate: name + 'I have reviewed this' -> APPROVED, who and when recorded",
                  "The physician sees the HIGH quote and source, types a name and confirms.")
        show_high_evidence(now)
        self.run(f"approve {hid} Dr. Demo   (confirmation = yes)")
        r = await self.call("approve_proposal", {"proposal_id": hid, "approver": "Dr. Demo", "acknowledged": True})
        show_decision(r)
        self.expect("APPROVED by Dr. Demo with a timestamp",
                    r["status"] == "APPROVED" and r.get("approved_by") == "Dr. Demo" and bool(r.get("approved_at")))
        self.run(f"save {hid}")
        r = await self.call("save_schedule", {"proposal_id": hid})
        show_decision(r)
        self.expect("after approval the check can be saved", r["status"] == "SAVED")
        self.wait()

        # 7 -------------------------------------------------------------------------------
        self.step("The physician can also REJECT a HIGH interaction",
                  "clarithromycin + simvastatin is HIGH (myopathy risk). Rejecting needs a name; a rejected check\n"
                  " can never be saved or approved.")
        self.run("check clarithromycin simvastatin")
        h2 = await self.call("propose_schedule", {"drugs": ["clarithromycin", "simvastatin"]})
        show_check(h2)
        self.run(f"reject {h2['proposal_id']} Dr. Demo")
        r = await self.call("reject_proposal", {"proposal_id": h2["proposal_id"], "approver": "Dr. Demo"})
        show_decision(r)
        s = await self.call("save_schedule", {"proposal_id": h2["proposal_id"]})
        a = await self.call("approve_proposal", {"proposal_id": h2["proposal_id"], "approver": "Dr. Demo", "acknowledged": True})
        self.expect("REJECTED with who and when; save and approve are then REFUSED",
                    r["status"] == "REJECTED" and bool(r.get("rejected_at")) and s["status"] == "REFUSED" and a["status"] == "REFUSED")
        self.wait()

        # 8 -------------------------------------------------------------------------------
        self.step("No HIGH interaction -> OK, no physician review needed",
                  "simvastatin + amlodipine is only MODERATE. It is shown with its quote, status is OK and it can be\n"
                  " saved directly. (The review gate applies to HIGH only.)")
        self.run("check simvastatin amlodipine")
        m = await self.call("propose_schedule", {"drugs": ["simvastatin", "amlodipine"]})
        show_check(m)
        self.expect("status OK, review not required", m["status"] == "OK" and m["review_required"] is False)
        self.run(f"save {m['proposal_id']}")
        r = await self.call("save_schedule", {"proposal_id": m["proposal_id"]})
        show_decision(r)
        self.expect("saved directly", r["status"] == "SAVED")
        self.wait()

        # 9 -------------------------------------------------------------------------------
        self.step("Input guardrails: unknown drug, duplicates, too many drugs",
                  "Unknown drugs are refused (no invented information); duplicates and more than 10 drugs are refused too.")
        self.run("check warfarin morphine")
        u = await self.call("propose_schedule", {"drugs": ["warfarin", "morphine"]})
        show_check(u)
        self.run("check warfarin warfarin")
        d = await self.call("propose_schedule", {"drugs": ["warfarin", "warfarin"]})
        show_check(d)
        self.run("check <11 drugs>")
        t = await self.call("propose_schedule", {"drugs": ["warfarin"] * 11})
        show_check(t)
        self.expect("all three REFUSED", all(x["status"] == "REFUSED" for x in (u, d, t)))
        self.wait()

        # 10 ------------------------------------------------------------------------------
        self.step("Leaflet question (answers only from the stored leaflet text)",
                  "With LLM_PROVIDER=fake the answer text is a fixed placeholder; the source and the disclaimer are real.")
        self.run("ask metformin Can I drink alcohol?")
        a = await self.call("ask_leaflet", {"drug": "metformin", "question": "Can I drink alcohol?"})
        print(f"  Status: {status_label(a['status'])}   answer: {a.get('answer')}")
        print(f"  source: {a.get('source')}   {a.get('disclaimer', '')}")
        self.run("ask morphine What is the dose?")
        a2 = await self.call("ask_leaflet", {"drug": "morphine", "question": "What is the dose?"})
        print(f"  Status: {status_label(a2['status'])}   {a2.get('reason')}")
        self.expect("known drug OK with source; unknown drug REFUSED",
                    a["status"] in ("OK", "DEGRADED") and a2["status"] == "REFUSED")

        bad = [label for label, ok in self.results if not ok]
        print("\n" + cyan("=" * WIDTH))
        print(bold(f" Demo finished: {len(self.results) - len(bad)}/{len(self.results)} expectations met"))
        for label in bad:
            print(f"  {red('UNEXPECTED:')} {label}")
        print(cyan("=" * WIDTH))
        if bad:
            raise SystemExit(1)


# ---- free interactive mode -------------------------------------------------------------
async def interactive(client: Client) -> None:
    print("=== MedRx Doctor MVP (teaching prototype, not medical advice) ===")
    print("Tip: 'python demo_cli.py --demo' runs the guided step-by-step walkthrough.")
    print("Commands: check <drug1> <drug2> ... | ask <drug> <question> | approve <id> <name> | reject <id> <name> | save <id> | quit")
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
            show_high_evidence(cur)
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


async def main() -> None:
    args = sys.argv[1:]
    if any(a in ("-h", "--help") for a in args):
        print(__doc__)
        return
    async with Client(mcp) as client:
        if "--demo" in args or "demo" in args:
            await Demo(client, auto="--auto" in args).main()
        else:
            await interactive(client)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDemo stopped.")
