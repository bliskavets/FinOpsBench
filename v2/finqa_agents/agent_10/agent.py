import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_plan_identifier,
    fetch_plan_assets,
    calculate_difference,
    list_plans_by_category,
    fetch_annual_contribution,
    DB_PATH,
)
from synthetic_db_generator_augmented import create_augmented_db

# ---------------------------------------------------------------------------
# Ensure the SQLite database exists **before** any tool is invoked
# ---------------------------------------------------------------------------
if not os.path.exists(DB_PATH):
    # Lazily generate the augmented DB (idempotent)
    create_augmented_db(DB_PATH)

# ---------------------------------------------------------------------------
# Wrap each function with @tool so the agent can call it
# ---------------------------------------------------------------------------

@make_tool
def resolve_plan_identifier_tool(identifier: str) -> int:  # noqa: D401
    """Return the internal numerical plan-ID that corresponds to *identifier*.

    Args:
        identifier: Human-readable plan name or any known alias (case-insensitive).

    Returns:
        Integer primary-key ID used internally by the database.
    """
    return resolve_plan_identifier(identifier)


@make_tool
def fetch_plan_assets_tool(plan_id: int, fiscal_year: int) -> float:  # noqa: D401
    """Fetch net assets (USD *millions*) for *plan_id* in *fiscal_year*.

    Args:
        plan_id: Internal plan identifier obtained from *resolve_plan_identifier_tool*.
        fiscal_year: Four-digit fiscal year (e.g. 2008).

    Returns:
        Net assets expressed in millions of U.S. dollars.
    """
    return fetch_plan_assets(plan_id, fiscal_year)


@make_tool
def calculate_difference_tool(later_value: float, earlier_value: float) -> float:  # noqa: D401
    """Compute *later_value − earlier_value* rounded to one decimal place.

    Args:
        later_value: The value from the later period (e.g. 2008).
        earlier_value: The value from the earlier period (e.g. 2007).

    Returns:
        The arithmetic difference rounded to one decimal place.
    """
    return calculate_difference(later_value, earlier_value)


# ――― Optional / distractor tools (not required for optimal solve path) ――――

@make_tool
def list_plans_by_category_tool(category: str) -> List[str]:
    """List names of all plans that belong to *category*.

    Args:
        category: Plan category such as "Defined Contribution" or "Defined Benefit".

    Returns:
        A list of plan names in the requested category.
    """
    return list_plans_by_category(category)


@make_tool
def fetch_annual_contribution_tool(plan_id: int, fiscal_year: int) -> float:
    """Return total *contributions* (USD millions) made to a plan in a year.

    Args:
        plan_id: Internal plan identifier.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Total contributions in millions of U.S. dollars.
    """
    return fetch_annual_contribution(plan_id, fiscal_year)


# ---------------------------------------------------------------------------
# Helper to construct a smolagents ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to the finance tools."""

    tools = [
        resolve_plan_identifier_tool,
        fetch_plan_assets_tool,
        calculate_difference_tool,
        list_plans_by_category_tool,
        fetch_annual_contribution_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,  # concise; full trace written separately
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-use.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool calls",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Serialise verbose trace for debugging purposes
    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
