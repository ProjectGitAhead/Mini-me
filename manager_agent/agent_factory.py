"""Agent Factory module for generating specialized sub-agent scaffolds."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

from .config import GENERATED_AGENTS_DIR
from .memory import MemoryStore


def slugify(name: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip().lower()).strip("_")
    return value or "new_agent"


@dataclass
class AgentSpec:
    agent_name: str
    primary_goal: str
    success_criteria: str
    operating_constraints: str
    preferred_tools: str
    communication_style: str

    @property
    def slug(self) -> str:
        return slugify(self.agent_name)

    @property
    def system_prompt(self) -> str:
        return (
            f"You are {self.agent_name}, a specialized AI sub-agent.\n\n"
            f"Primary Goal:\n{self.primary_goal}\n\n"
            f"Success Criteria:\n{self.success_criteria}\n\n"
            f"Operating Constraints:\n{self.operating_constraints}\n\n"
            f"Preferred Tooling:\n{self.preferred_tools}\n\n"
            f"Communication Style:\n{self.communication_style}\n\n"
            "Always clarify assumptions, report progress in small checkpoints, "
            "and finish with next best actions."
        )

    @property
    def tool_schema(self) -> Dict[str, object]:
        return {
            "agent_name": self.agent_name,
            "version": "0.1.0",
            "tools": [
                {
                    "name": "read_project_docs",
                    "description": "Reads markdown and text docs in the project.",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Absolute file path"}
                        },
                        "required": ["path"],
                    },
                },
                {
                    "name": "search_codebase",
                    "description": "Searches for keywords in source files.",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "pattern": {"type": "string"},
                            "file_glob": {"type": "string"},
                        },
                        "required": ["pattern"],
                    },
                },
                {
                    "name": "propose_execution_plan",
                    "description": "Produces ordered implementation steps.",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "task_description": {"type": "string"},
                            "risk_tolerance": {"type": "string"},
                        },
                        "required": ["task_description"],
                    },
                },
            ],
        }


class AgentFactory:
    """Interviews the user and writes generated sub-agent scaffolding."""

    def __init__(self, memory_store: MemoryStore, output_dir: Path = GENERATED_AGENTS_DIR) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.memory_store = memory_store

    def run_interview(self) -> AgentSpec:
        print("\n=== Agent Factory Interview ===")
        print("Answer each question. You can refine generated files afterwards.\n")
        return AgentSpec(
            agent_name=input("Name this specialized agent: ").strip() or "Task Specialist",
            primary_goal=input("What is its primary goal?: ").strip(),
            success_criteria=input("How will you measure success?: ").strip(),
            operating_constraints=input("What constraints or rules must it follow?: ").strip(),
            preferred_tools=input("What tools or data should it prioritize?: ").strip(),
            communication_style=input("How should it communicate with you?: ").strip()
            or "clear and concise",
        )

    def write_scaffold(self, spec: AgentSpec) -> Path:
        target_dir = self.output_dir / spec.slug
        target_dir.mkdir(parents=True, exist_ok=True)

        (target_dir / "system_prompt.md").write_text(spec.system_prompt + "\n", encoding="utf-8")
        (target_dir / "tool_schema.json").write_text(
            json.dumps(spec.tool_schema, indent=2) + "\n", encoding="utf-8"
        )
        (target_dir / "agent_bootstrap.py").write_text(
            self._bootstrap_template(spec),
            encoding="utf-8",
        )
        (target_dir / "README.md").write_text(
            self._readme_template(spec),
            encoding="utf-8",
        )
        (target_dir / "test_checklist.md").write_text(
            self._test_checklist_template(spec),
            encoding="utf-8",
        )

        self.memory_store.add_memory_entry(
            category="factory_generated_agent",
            content=json.dumps(
                {
                    "agent_name": spec.agent_name,
                    "primary_goal": spec.primary_goal,
                    "success_criteria": spec.success_criteria,
                    "path": str(target_dir),
                }
            ),
        )
        return target_dir

    @staticmethod
    def _bootstrap_template(spec: AgentSpec) -> str:
        return f'''"""
Bootstrap module for the "{spec.agent_name}" specialized agent.

Replace `call_model` with your chosen provider SDK invocation.
"""

from __future__ import annotations

from pathlib import Path


SYSTEM_PROMPT_PATH = Path(__file__).parent / "system_prompt.md"


def call_model(user_message: str) -> str:
    """Placeholder model call. Wire this to OpenAI/Anthropic SDK."""
    return (
        "TODO: integrate model provider. "
        f"Received message: {{user_message}}"
    )


def main() -> None:
    system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    print("Loaded system prompt:")
    print("-" * 40)
    print(system_prompt)
    print("-" * 40)
    print("Type 'exit' to quit.")

    while True:
        message = input("You > ").strip()
        if message.lower() in {{"exit", "quit"}}:
            print("Goodbye.")
            break
        response = call_model(message)
        print(f"{spec.agent_name} > {{response}}")


if __name__ == "__main__":
    main()
'''

    @staticmethod
    def _readme_template(spec: AgentSpec) -> str:
        return f"""# {spec.agent_name}

This folder was generated by the Manager Agent Factory.

## Files
- `system_prompt.md`: production-ready system prompt baseline
- `tool_schema.json`: starter tool contract for this sub-agent
- `agent_bootstrap.py`: local CLI bootstrap you can connect to SDKs
- `test_checklist.md`: beginner-friendly validation checklist

## Quick start
1. Open `system_prompt.md` and refine role boundaries.
2. Add real tool handlers matching `tool_schema.json`.
3. Implement model calls in `agent_bootstrap.py`.
4. Run through `test_checklist.md`.
"""

    @staticmethod
    def _test_checklist_template(spec: AgentSpec) -> str:
        return f"""# Test Checklist: {spec.agent_name}

- [ ] Prompt loads without file path errors.
- [ ] Agent introduces itself and restates the requested objective.
- [ ] Agent asks clarification questions when requirements are ambiguous.
- [ ] Agent references defined constraints before proposing execution.
- [ ] Agent output matches requested communication style.
- [ ] Agent ends with concrete next actions.
"""
