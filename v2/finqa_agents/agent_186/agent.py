import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment must have smolagents
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_subcategories,
    get_year_end_aum,
    aggregate_aum,
    calculate_percentage,
    list_root_categories,
    get_daily_net_flow,
    get_random_equity_aum,
)

###############################################################################
#  Tool wrappers (each needs a complete Google-style docstring for smolagents)
###############################################################################


@_make_tool
def list_subcategories_tool(parent_category: str) -> List[str]:
    """Return the *direct* sub-categories of a parent category.

    Args:
        parent_category: Name of the parent category (case-insensitive).

    Returns:
        A list of category names that are immediate children of *parent_category*.
    """
    return list_subcategories(parent_category)


@_make_tool
def get_year_end_aum_tool(category: str, year: int = 2015) -> Optional[float]:
    """Fetch the year-end AUM for a given category and year.

    Args:
        category: Category whose AUM is requested.
        year: Calendar year of interest (defaults to 2015).

    Returns:
        The AUM in *millions* of USD if available, otherwise ``None``.
    """
    return get_year_end_aum(category, year)


@_make_tool
def aggregate_aum_tool(categories: List[str], year: int = 2015) -> float:
    """Sum the AUM figures for several categories in the specified year.

    Args:
        categories: A list of category names to aggregate.
        year: Calendar year whose AUM figures should be summed (default 2015).

    Returns:
        The total AUM (in millions of USD) for the supplied categories.
    """
    return aggregate_aum(categories, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Format *part / whole* as a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        precision: Number of digits after the decimal point (default 2).

    Returns:
        A string like "12.34%" representing the ratio.
    """
    return calculate_percentage(part, whole, precision)

# ---------------------- Distractor / auxiliary tools -----------------------


@_make_tool
def list_root_categories_tool() -> List[str]:
    """Return all top-level (root) categories.

    Args:
        None

    Returns:
        A list of root-level category names present in the database.
    """
    return list_root_categories()


@_make_tool
def get_daily_net_flow_tool(category: str, date_iso: str) -> Optional[float]:
    """Return the net flow for *category* on a specific date.

    Args:
        category: Category whose flow is requested.
        date_iso: Date in ISO format (YYYY-MM-DD).

    Returns:
        The net flow in millions of USD for that day, or ``None`` if missing.
    """
    return get_daily_net_flow(category, date_iso)


@_make_tool
def get_random_equity_aum_tool(year: int = 2015) -> Optional[float]:
    """Return the equity AUM for a given year (primarily a distraction).

    Args:
        year: Calendar year (defaults to 2015).

    Returns:
        Equity AUM in millions of USD if the figure exists, else ``None``.
    """
    return get_random_equity_aum(year)


###############################################################################
#                           Build the smolagents agent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to all exposed tools.

    Args:
        model_name: Identifier of the chat model (e.g., ``gpt-3.5-turbo-0613``).
        api_key: API key for the LLM provider (OpenAI compatible).
        api_base: Optional custom base URL for the API.

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tool_objects: List[Tool] = [
        list_subcategories_tool,
        get_year_end_aum_tool,
        aggregate_aum_tool,
        calculate_percentage_tool,
        list_root_categories_tool,
        get_daily_net_flow_tool,
        get_random_equity_aum_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit detailed traces for debugging
        return_full_result=True,
    )


###############################################################################
#                                    CLI
###############################################################################

def main() -> None:
    """Entry-point executed by the evaluation harness."""

    parser = argparse.ArgumentParser(description="Run the tool-calling LLM agent on the provided prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path where reasoning / traces will be stored (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # `smolagents` returns an object with an ``output`` attribute
    final_answer: str = getattr(agent_result, "output", str(agent_result)).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "raw_result": str(agent_result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()