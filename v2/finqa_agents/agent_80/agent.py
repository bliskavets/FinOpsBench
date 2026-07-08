import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific functions exposed in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plans,
    list_plan_aliases,
    resolve_plan_alias,
    get_canonical_name,
    get_plan_type,
    list_obligation_years,
    get_obligation_amount,
    compute_percentage_change,
    get_contribution_amount,
    list_lease_locations,
    get_annual_rent,
)

###############################################################################
# Helper: wrap every callable from tools_augmented with the smol-agents @tool
# decorator.  IMPORTANT – the docstring **must** describe every parameter so
# that smolagents can generate a JSON schema for the function.
###############################################################################


@_make_tool
def list_all_plans_tool() -> List[Tuple[int, str]]:
    """Return a list of every registered plan in the system.

    Returns:
        A list of tuples, each containing:
            • plan_id (int) – internal identifier.
            • canonical_name (str) – formal plan name.
    """
    return list_all_plans()


@_make_tool
def list_plan_aliases_tool(plan_id: int) -> List[str]:
    """Return all aliases recorded for a given plan.

    Args:
        plan_id: Internal identifier of the plan whose aliases are requested.

    Returns:
        A list of alias strings associated with the supplied plan_id.
    """
    return list_plan_aliases(plan_id)


@_make_tool
def resolve_plan_alias_tool(alias: str) -> Optional[int]:
    """Resolve a human-friendly alias into the internal plan_id.

    Args:
        alias: The textual alias to look up (case-insensitive).

    Returns:
        The corresponding plan_id if the alias is known, otherwise *None*.
    """
    return resolve_plan_alias(alias)


@_make_tool
def get_canonical_name_tool(plan_id: int) -> str:
    """Fetch the canonical name for the specified plan.

    Args:
        plan_id: Internal identifier of the plan.

    Returns:
        The canonical (official) name of the plan.
    """
    return get_canonical_name(plan_id)


@_make_tool
def get_plan_type_tool(plan_id: int) -> str:
    """Return the category / type assigned to the plan.

    Args:
        plan_id: Internal identifier of the plan.

    Returns:
        A string describing the plan category (e.g. "pension", "savings").
    """
    return get_plan_type(plan_id)


@_make_tool
def list_obligation_years_tool(plan_id: int) -> List[int]:
    """List fiscal years for which obligation data exists.

    Args:
        plan_id: Internal identifier of the plan.

    Returns:
        An ascending list of 4-digit fiscal years (ints).
    """
    return list_obligation_years(plan_id)


@_make_tool
def get_obligation_amount_tool(plan_id: int, year: int) -> float:
    """Retrieve the obligation amount (in millions of USD) for a given year.

    Args:
        plan_id: Internal identifier of the plan.
        year:   Four-digit fiscal year (e.g. 2012).

    Returns:
        Obligation amount expressed in *millions* of dollars.
    """
    return get_obligation_amount(plan_id, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value:   The more recent value.
        old_value:   The baseline / earlier value.
        precision:   Decimal places to include in the formatted string.

    Returns:
        The percentage change formatted as a string, e.g. "5.1%".
    """
    return compute_percentage_change(new_value, old_value, precision)

###############################################################################
# Decoy / non-essential tools – included to mirror full public toolkit
###############################################################################


@_make_tool
def get_contribution_amount_tool(plan_id: int, year: int) -> float:
    """Return the contribution amount for the plan & year (noise utility).

    Args:
        plan_id: Internal identifier for the plan.
        year:    Four-digit fiscal year.

    Returns:
        Contribution amount in millions of USD.
    """
    return get_contribution_amount(plan_id, year)


@_make_tool
def list_lease_locations_tool() -> List[str]:
    """Return all lease locations tracked in the database (distraction)."""
    return list_lease_locations()


@_make_tool
def get_annual_rent_tool(location: str) -> float:
    """Return the annual rent for a specific lease location (noise utility).

    Args:
        location: The textual name of the lease location (case-insensitive).

    Returns:
        Annual rent in millions of USD for the requested location.
    """
    return get_annual_rent(location)


# ---------------------------------------------------------------------------
# Build a ToolCallingAgent that can utilise the above tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Name / ID of the chat model to use (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (if required).
        api_base:   Override for the provider base URL (optional).

    Returns:
        A configured ToolCallingAgent ready to accept prompts.
    """

    tool_objects: List[Tool] = [
        list_all_plans_tool,
        list_plan_aliases_tool,
        resolve_plan_alias_tool,
        get_canonical_name_tool,
        get_plan_type_tool,
        list_obligation_years_tool,
        get_obligation_amount_tool,
        compute_percentage_change_tool,
        # decoys
        get_contribution_amount_tool,
        list_lease_locations_tool,
        get_annual_rent_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit detailed traces for debug
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool call history",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_response = agent.run(system_prompt)

    # `agent_response` is an AgentResponse object – `.output` holds final answer
    final_answer: str = agent_response.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_response.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
