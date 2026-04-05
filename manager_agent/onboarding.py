"""Onboarding and interaction guidance loop.

This module teaches users how to communicate with the Manager Agent and
collects high-signal operational preferences.
"""

from __future__ import annotations

from dataclasses import dataclass

from .memory import MemoryStore


@dataclass
class OnboardingResult:
    communication_style: str
    workflow_goal: str
    non_negotiables: str


class OnboardingGuide:
    """Interactive helper for first-time setup and communication coaching."""

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def run(self) -> OnboardingResult:
        print("\n=== Manager Agent Onboarding ===")
        print(
            "I will help you set up a productive loop. Short, concrete answers are best.\n"
        )

        self._teach_request_format()
        communication_style = input(
            "How do you prefer responses? (concise, detailed, mixed): "
        ).strip() or "mixed"
        workflow_goal = input("What is your current main project goal? ").strip()
        non_negotiables = input(
            "List your non-negotiable rules (style, safety, approval boundaries): "
        ).strip()

        self.memory.upsert_preference("communication_style", communication_style)
        self.memory.upsert_preference("workflow_goal", workflow_goal)
        self.memory.upsert_preference("non_negotiables", non_negotiables)
        self.memory.add_memory_entry(
            category="onboarding_completed",
            content=(
                "Onboarding captured style={style}, goal={goal}".format(
                    style=communication_style, goal=workflow_goal
                )
            ),
        )

        print("\nOnboarding saved. You can update these anytime from the menu.\n")
        return OnboardingResult(
            communication_style=communication_style,
            workflow_goal=workflow_goal,
            non_negotiables=non_negotiables,
        )

    def _teach_request_format(self) -> None:
        print("How to ask for high-quality help:")
        print("1) Context: where you are stuck and why it matters.")
        print("2) Objective: what success looks like.")
        print("3) Constraints: tools, stack, style, deadlines, and approvals.")
        print("4) Output format: checklist, code patch, architecture memo, etc.")
        print(
            "\nExample:\n"
            "- Context: I have a FastAPI service with flaky tests.\n"
            "- Objective: make tests deterministic.\n"
            "- Constraints: keep pytest, no new paid tools.\n"
            "- Output: root-cause summary + patch + test command.\n"
        )
