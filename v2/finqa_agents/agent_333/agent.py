import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (will be available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions – imported from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_categories,
    list_lease_periods,
    get_commitment_amount,
    list_commitments_for_category,
    get_total_commitments_for_category,
    get_total_derivative_exposure,
    get_largest_guarantee_max_obligation,
)

###############################################################################
# Wrapper functions exposed to the LLM agent via @tool decorator
###############################################################################


@_tool
def list_lease_categories_tool() -> List[str]:
    """Return all lease-commitment categories available in the database."""

    return list_lease_categories()


@_tool
def list_lease_periods_tool() -> List[str]:
    """Return the textual labels of all lease periods, e.g. "2017", "thereafter"."""

    return list_lease_periods()


@_tool
def get_commitment_amount_tool(category_name: str, period_label: str) -> float:
    """Return the commitment amount for a given lease *category* and *period*.

    Args:
        category_name: The name of the lease category (for example, "operating" or
            "capital").  The value **must** exactly match one of the strings
            returned by ``list_lease_categories_tool``.
        period_label: The period bucket for which the commitment is requested
            (for example, "2017", "2020", or "thereafter").  The value **must**
            exactly match one of the strings returned by ``list_lease_periods_tool``.

    Returns:
        The commitment amount expressed in millions of U.S. dollars.
    """

    return get_commitment_amount(category_name, period_label)


@_tool
def list_commitments_for_category_tool(category_name: str) -> List[Tuple[str, float]]:
    """Return every (period, amount) pair for the specified lease category.

    Args:
        category_name: Lease-category name as returned by
            ``list_lease_categories_tool``.

    Returns:
        A list of tuples where each tuple contains:
        • period label (str)
        • commitment amount in millions of U.S. dollars (float)
    """

    return list_commitments_for_category(category_name)


@_tool
def get_total_commitments_for_category_tool(category_name: str) -> float:
    """Return the total (sum of all periods) commitment for the given category.

    Args:
        category_name: Lease-category name as returned by
            ``list_lease_categories_tool``.

    Returns:
        Total commitment amount in millions of U.S. dollars.
    """

    return get_total_commitments_for_category(category_name)

###############################################################################
# Distraction / optional tools (not required for the optimal solution)
###############################################################################


@_tool
def get_total_derivative_exposure_tool() -> float:
    """Return the aggregate net market exposure of all derivative contracts."""

    return get_total_derivative_exposure()


@_tool
def get_largest_guarantee_max_obligation_tool() -> Tuple[int, float]:
    """Return the (ID, max_obligation) of the single largest guarantee on file."""

    return get_largest_guarantee_max_obligation()


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired to the above wrappers
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent instance."""

    tools = [
        list_lease_categories_tool,
        list_lease_periods_tool,
        get_commitment_amount_tool,
        list_commitments_for_category_tool,
        get_total_commitments_for_category_tool,
        # Distraction tools
        get_total_derivative_exposure_tool,
        get_largest_guarantee_max_obligation_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent on the given system prompt and save its outputs."""

    parser = argparse.ArgumentParser(description="Run the lease-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (if any)")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
