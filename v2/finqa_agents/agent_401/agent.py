import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in eval infra
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units as _list_business_units,
    get_business_unit_details as _get_business_unit_details,
    list_metric_names as _list_metric_names,
    get_metric_info as _get_metric_info,
    fetch_financial_fact as _fetch_financial_fact,
    convert_to_usd as _convert_to_usd,
    compute_ratio as _compute_ratio,
    get_random_comment_on_fact as _get_random_comment_on_fact,
)

###############################################################################
#                            Tool wrappers                                    #
# We wrap every low-level function so that its docstring follows the          #
# convention expected by *smolagents* (i.e. explicit ``Args`` / ``Returns``). #
###############################################################################

@_make_tool
def list_business_units_tool() -> List[str]:
    """Return the list of all business-unit names stored in the analytics DB.

    Returns:
        A list of strings where each element is a business-unit canonical name.
    """
    return _list_business_units()


@_make_tool
def get_business_unit_details_tool(keyword: str) -> List[tuple]:
    """Fuzzy-search business units whose name contains *keyword*.

    Args:
        keyword: Case-insensitive substring to look for in business-unit names.

    Returns:
        A list of tuples ``(id, name, region, segment)`` matching the search.
    """
    return _get_business_unit_details(keyword)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """List all canonical metric names available in the dataset.

    Returns:
        A list of metric names as strings.
    """
    return _list_metric_names()


@_make_tool
def get_metric_info_tool(keyword: str) -> List[tuple]:
    """Fuzzy-search metrics whose *name* contains the supplied *keyword*.

    Args:
        keyword: Case-insensitive substring to search for within metric names.

    Returns:
        A list of tuples ``(id, name, category)`` describing matching metrics.
    """
    return _get_metric_info(keyword)


@_make_tool
def fetch_financial_fact_tool(business_unit_id: int, metric_id: int, year: int) -> Dict[str, Any]:
    """Retrieve a single financial fact (value & currency) from the database.

    Args:
        business_unit_id: Unique identifier of the business unit.
        metric_id:         Unique identifier of the metric.
        year:              Fiscal year (e.g., 2008).

    Returns:
        Dictionary with keys ``id, value_million, currency``.
    """
    return _fetch_financial_fact(business_unit_id, metric_id, year)


@_make_tool
def convert_to_usd_tool(value: float, currency: str, year: int) -> float:
    """Convert *value* expressed in *currency* to USD using the year-specific FX rate.

    Args:
        value:    Monetary amount to convert.
        currency: ISO currency code of the *value* (e.g., 'EUR').
        year:     Fiscal year of the transaction — used to pick the FX rate.

    Returns:
        The amount converted to USD (same unit as *value*).
    """
    return _convert_to_usd(value, currency, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute *numerator / denominator* and round it.

    Args:
        numerator:   The value that appears in the numerator.
        denominator: The value that appears in the denominator (must be non-zero).
        decimals:    Number of decimal places to round the result to (default 2).

    Returns:
        The rounded ratio.
    """
    return _compute_ratio(numerator, denominator, decimals)


@_make_tool
def get_random_comment_on_fact_tool(fact_id: int) -> str:
    """Retrieve a comment (if any) attached to *fact_id* — purely informational.

    Args:
        fact_id: Identifier of the financial fact.

    Returns:
        A comment string or an empty string if no comment exists.
    """
    return _get_random_comment_on_fact(fact_id)


# List of all tool objects exposed to the agent
ALL_TOOLS = [
    list_business_units_tool,
    get_business_unit_details_tool,
    list_metric_names_tool,
    get_metric_info_tool,
    fetch_financial_fact_tool,
    convert_to_usd_tool,
    compute_ratio_tool,
    get_random_comment_on_fact_tool,
]

###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to *ALL_TOOLS*."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,            # safeguard against infinite loops
        verbosity_level=20,      # detailed trace captured in --output_verbose
        return_full_result=True, # we need the full RunResult for debugging
    )
    return agent

###############################################################################
#                               CLI                                           #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood is acceptable
    """Run the LLM-powered agent on the given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool-calling capabilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where ONLY the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose agent output (thoughts, tool calls)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / Azure chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the chat-model provider")
    parser.add_argument("--api_base", default=None, help="Optional non-default base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate agent & run -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
