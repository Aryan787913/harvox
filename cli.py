#!/usr/bin/env python3
"""Simulated-call harness: run a full KisanVaani conversation in text.

Usage:
  python cli.py            # interactive simulated call
  python cli.py --demo     # scripted Hindi demo call (judge-friendly)
  python cli.py --demo-en  # scripted English demo call
"""
import sys

from kisanvaani.agent import KisanVaaniAgent

DEMO_HI = ["मुझे प्याज़ बेचना है", "हां", "मैं नाशिक से हूँ", "हां", "नहीं"]
DEMO_EN = ["I want to sell onion", "yes", "I am from Nashik", "yes", "no"]


def run_script(lines: list[str]) -> None:
    agent = KisanVaaniAgent()
    turn = agent.start()
    print(f"🤖 KisanVaani: {turn.reply}")
    for line in lines:
        print(f"📞 Caller: {line}")
        turn = agent.handle(line)
        print(f"🤖 KisanVaani: {turn.reply}")
        if turn.sms_card:
            print("\n📩 SMS card sent to caller's phone:")
            print("-" * 44)
            print(turn.sms_card)
            print("-" * 44 + "\n")
        if turn.done:
            break


def run_interactive() -> None:
    agent = KisanVaaniAgent()
    turn = agent.start()
    print(f"🤖 KisanVaani: {turn.reply}")
    while not turn.done:
        try:
            line = input("📞 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        turn = agent.handle(line)
        print(f"🤖 KisanVaani: {turn.reply}")
        if turn.sms_card:
            print("\n📩 SMS card:\n" + "-" * 44 + f"\n{turn.sms_card}\n" + "-" * 44)


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_script(DEMO_HI)
    elif "--demo-en" in sys.argv:
        run_script(DEMO_EN)
    else:
        run_interactive()
