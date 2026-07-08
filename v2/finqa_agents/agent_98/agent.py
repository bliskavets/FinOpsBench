import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it with\n"
        "    pip install smolagents\n"
        "before executing the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions that sit on top of the *augmented* database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligation_categories,
    get_category_id,
    get_total_for_category_id,
    get_payment_buckets,
    get_contractual_obligations_total,
    # Distractors – intentionally exposed to enlarge the action-space
    get_inventory_facility_overview,
    get_debt_issuances_after_year,
)

###############################################################################
#                                Tool wrappers                                #
###############################################################################


@_make_tool
def list_all_obligation_categories_tool() -> List[str]:
    """Return every obligation category name present in the database."""

    return list_all_obligation_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal database identifier for a given obligation category.

    Args:
        category_name (str): The obligation category name (case-insensitive).

    Returns:
        int: Primary-key id corresponding to the supplied category.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_for_category_id_tool(category_id: int) -> float:
    """Return the total undiscounted amount (in millions) for a category.

    Args:
        category_id (int): Identifier obtained from ``get_category_id_tool``.

    Returns:
        float: Total undiscounted amount (USD, millions) for the category.
    """

    return get_total_for_category_id(category_id)


@_make_tool
def get_payment_buckets_tool(category_name: str) -> Dict[str, float]:
    """Return the maturity-bucket breakdown for a given obligation category.

    Args:
        category_name (str): The obligation category whose schedule you want.

    Returns:
        Dict[str, float]: Mapping of bucket labels (e.g. "<1", "1-3") to their
        respective amounts (USD, millions).
    """

    return get_payment_buckets(category_name)


@_make_tool
def get_contractual_obligations_total_tool() -> float:
    """Return the aggregate "total contractual obligations" amount (in millions)."""

    return get_contractual_obligations_total()

###############################################################################
# Distractor wrappers – *not* required for the optimal reasoning path          #
###############################################################################


@_make_tool
def get_inventory_facility_overview_tool() -> List[tuple]:
    """Return information about inventory-financing facilities (distractor)."""

    return get_inventory_facility_overview()


@_make_tool
def get_debt_issuances_after_year_tool(year: int) -> List[Dict[str, float]]:
    """Return a list of debt issuances that mature strictly after *year* (distractor).

    Args:
        year (int): Year after which maturities should be returned.

    Returns:
        list: A list of dictionaries describing each matching issuance.
    """

    return get_debt_issuances_after_year(year)


###############################################################################
#                          Helper to build the agent                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all wrapped tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tool_objects: List[Tool] = [
        list_all_obligation_categories_tool,
        get_category_id_tool,
        get_total_for_category_id_tool,
        get_payment_buckets_tool,
        get_contractual_obligations_total_tool,
        # Distractors
        get_inventory_facility_overview_tool,
        get_debt_issuances_after_year_tool,
    ]

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


###############################################################################
#                                CLI wrapper                                   #
###############################################################################

def main() -> None:
    """Run the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File to write the agent's reasoning / tool-call trace (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)

    args = parser.parse_args()

    system_prompt: str = Path(args.system_prompt_file).read_text()

    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # Let the agent reason & call tools internally.
    result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # Persist outputs                                                       
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
