#!/usr/bin/env python3
"""Simulated-call harness: run a full Harvox conversation in text.

Usage:
  python cli.py            # interactive simulated call (any country)
  python cli.py --demo-ke  # Kenya maize demo (English)
  python cli.py --demo-br  # Brazil coffee demo (Portuguese)
  python cli.py --demo-in  # India onion demo (Hindi)
  python cli.py --demo-mx  # Mexico maize demo (Spanish)
"""
import sys

from harvox.agent import HarvoxAgent

DEMOS = {
    "--demo-ke": ["Kenya", "yes", "I want to sell maize", "yes",
                  "I am near Nakuru", "yes", "no"],
    "--demo-br": ["Brasil", "sim", "quero vender café", "sim",
                  "estou perto de Uberlândia", "sim", "não"],
    "--demo-in": ["India", "yes", "मुझे प्याज़ बेचना है", "हां",
                  "मैं नाशिक से हूँ", "हां", "नहीं"],
    "--demo-mx": ["México", "sí", "quiero vender maíz", "sí",
                  "estoy cerca de Guadalajara", "sí", "no"],
    "--demo": ["Kenya", "yes", "I want to sell maize", "yes",
               "I am near Nakuru", "yes", "no"],
}


def run_script(lines: list[str]) -> None:
    agent = HarvoxAgent()
    turn = agent.start()
    print(f"🤖 Harvox: {turn.reply}")
    for line in lines:
        print(f"📞 Caller: {line}")
        turn = agent.handle(line)
        print(f"🤖 Harvox: {turn.reply}")
        if turn.sms_card:
            print("\n📩 SMS card sent to caller's phone:")
            print("-" * 52)
            print(turn.sms_card)
            print("-" * 52 + "\n")
        if turn.done:
            break


def run_interactive() -> None:
    agent = HarvoxAgent()
    turn = agent.start()
    print(f"🤖 Harvox: {turn.reply}")
    while not turn.done:
        try:
            line = input("📞 You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        turn = agent.handle(line)
        print(f"🤖 Harvox: {turn.reply}")
        if turn.sms_card:
            print("\n📩 SMS card:\n" + "-" * 52 + f"\n{turn.sms_card}\n" + "-" * 52)


if __name__ == "__main__":
    demo = next((v for k, v in DEMOS.items() if k in sys.argv), None)
    if demo:
        run_script(demo)
    else:
        run_interactive()
