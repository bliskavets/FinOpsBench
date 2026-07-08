import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents ----------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – present in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level helpers -----------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_year_labels_for_category,
    get_lease_payment_amount,
    get_total_lease_payments_for_category,
    list_locations,
    get_locations_for_category,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers (each must have a well-formed docstring) ----
# ---------------------------------------------------------------------------

@make_tool
def list_lease_categories_tool() -> List[str]:
    """Return all lease payment *category* names stored in the database."""

    return list_lease_categories()


@make_tool
def list_year_labels_for_category_tool(category_name: str) -> List[str]:
    """Return all year labels that have scheduled payments for *category_name*.

    Args:
        category_name: Name of the lease category (e.g. "Operating").

    Returns:
        A list of year-label strings such as ["2007", "2008", ...].
    """

    return list_year_labels_for_category(category_name)


@make_tool
def get_lease_payment_amount_tool(category_name: str, year_label: str) -> int:
    """Return the payment amount (in thousands USD) for the given inputs.

    Args:
        category_name: Lease category (e.g. "Operating").
        year_label:    Year label (e.g. "2008" or "2012 and thereafter").

    Returns:
        The payment amount expressed in thousands of U.S. dollars.
    """

    return get_lease_payment_amount(category_name, year_label)


@make_tool
def get_total_lease_payments_for_category_tool(category_name: str) -> int:
    """Return the *total* of all scheduled payments for *category_name*.

    Args:
        category_name: Lease category whose aggregate you need.

    Returns:
        Sum of payments across all years (thousands of dollars).
    """

    return get_total_lease_payments_for_category(category_name)


###############################################################################
# Distraction / supplementary tools (not necessary for optimal solution) ######
###############################################################################

@make_tool
def list_locations_tool() -> List[str]:
    """List the names of all facilities/locations stored in the database."""

    return list_locations()


@make_tool
def get_locations_for_category_tool(category_name: str) -> List[str]:
    """Return location names linked to payments in *category_name*.

    Args:
        category_name: Name of the lease category of interest.

    Returns:
        A list of location names.
    """

    return get_locations_for_category(category_name)


# ---------------------------------------------------------------------------
# Build the agent -----------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up to the toolbox defined above."""

    tool_objects = [
        list_lease_categories_tool,
        list_year_labels_for_category_tool,
        get_lease_payment_amount_tool,
        get_total_lease_payments_for_category_tool,
        list_locations_tool,
        get_locations_for_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous but finite budget
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI wrapper
    parser = argparse.ArgumentParser(description="Run the lease-payments QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # Persist outputs -----------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip())

    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "answer": agent_result.output,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
