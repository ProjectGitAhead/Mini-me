"""CLI entry point for the Project Engineer/Manager agent scaffold."""

from __future__ import annotations

import json
from textwrap import dedent

from .agent_factory import AgentFactory
from .config import GENERATED_AGENTS_DIR, ensure_directories
from .memory import MemoryStore
from .onboarding import OnboardingGuide
from .prompts import MANAGER_AGENT_SYSTEM_PROMPT


def print_menu() -> None:
    print(
        dedent(
            """
        ============================================================
        Project Engineer/Manager Agent - Local Starter CLI
        ============================================================
        1) Onboarding & Interaction Guide
        2) Memory: Update profile fields
        3) Memory: Add generic memory entry
        4) Memory: View profile + recent memory
        5) Agent Factory: Interview + Generate sub-agent scaffold
        6) Show master system prompt
        0) Exit
        """
        ).strip()
    )


def ask_input(label: str) -> str:
    return input(f"{label}\n> ").strip()


def memory_update_profile(store: MemoryStore) -> None:
    print("Leave any field blank to keep existing value.")
    thinking_style = ask_input("Thinking style")
    workflow_preferences = ask_input("Workflow preferences")
    operational_rules = ask_input("Operational rules")

    profile = store.update_profile(
        thinking_style=thinking_style if thinking_style else None,
        workflow_preferences=workflow_preferences if workflow_preferences else None,
        operational_rules=operational_rules if operational_rules else None,
    )
    print("\nProfile updated:")
    print(json.dumps(profile.__dict__, indent=2))


def memory_add_entry(store: MemoryStore) -> None:
    category = ask_input("Entry category (example: meeting, coding_rule, idea)")
    content = ask_input("Entry content")
    if not category or not content:
        print("Category and content are required.")
        return
    store.add_memory_entry(category=category, content=content)
    print("Memory entry saved.")


def memory_show_summary(store: MemoryStore) -> None:
    profile = store.get_profile()
    entries = store.list_memory_entries(limit=10)
    print("\n--- User Profile ---")
    print(json.dumps(profile.__dict__, indent=2))
    print("\n--- Recent Memory Entries ---")
    print(json.dumps(entries, indent=2))


def run_factory(store: MemoryStore) -> None:
    factory = AgentFactory(output_dir=GENERATED_AGENTS_DIR, memory_store=store)
    spec = factory.run_interview()
    output_path = factory.write_scaffold(spec)
    print(f"\nSub-agent scaffold generated at: {output_path}")


def main() -> None:
    ensure_directories()
    store = MemoryStore()
    guide = OnboardingGuide(store)

    print("Welcome. Your local Project Engineer/Manager scaffold is ready.")

    while True:
        print()
        print_menu()
        choice = ask_input("Choose an option")

        if choice == "1":
            guide.run()
        elif choice == "2":
            memory_update_profile(store)
        elif choice == "3":
            memory_add_entry(store)
        elif choice == "4":
            memory_show_summary(store)
        elif choice == "5":
            run_factory(store)
        elif choice == "6":
            print("\n--- MASTER SYSTEM PROMPT ---\n")
            print(MANAGER_AGENT_SYSTEM_PROMPT)
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Invalid option. Please choose a menu number.")


if __name__ == "__main__":
    main()
