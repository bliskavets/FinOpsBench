import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# smolagents imports – raise a clear error if the lib is missing
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation image will have it
    raise ImportError(
        "The `smolagents` Python package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    get_segment_id_by_name,
    list_fiscal_years_for_segment,
    get_operating_margin,
    get_net_sales,
    get_backlog,
    get_operating_margins_bulk,
    average,
    random_financial_tip,
)

###############################################################################
#                         Wrapping helpers as tools                           #
###############################################################################
# smolagents generates the JSON schema for each tool from its *docstring*.    #
# Therefore every parameter **must** be documented in an "Args:" section.     #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the human-readable names of all business segments that exist in
    the synthetic finance database.

    Returns:
        A list of business-segment names (sorted alphabetically).
    """
    return list_business_segments()


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:  # noqa: D401
    """Translate a *segment name* to its internal numeric identifier.

    Args:
        segment_name: The exact business-segment name as returned by
            `list_business_segments_tool` (e.g. "Missiles and Fire Control").

    Returns:
        The integer `segment_id` used by the database.
    """
    return get_segment_id_by_name(segment_name)


@_make_tool
def list_fiscal_years_for_segment_tool(
    segment_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[int]:
    """List the fiscal years for which *segment_id* has data in the database.

    Args:
        segment_id: Numeric identifier obtained from
            `get_segment_id_by_name_tool`.
        start_year: Optional lower-bound year (inclusive). If omitted the
            search starts from the earliest year present.
        end_year: Optional upper-bound year (inclusive). If omitted the search
            runs up to the latest year present.

    Returns:
        A list of integer fiscal years sorted in ascending order.
    """
    return list_fiscal_years_for_segment(segment_id, start_year, end_year)


@_make_tool
def get_operating_margin_tool(segment_id: int, fiscal_year: int) -> float:
    """Retrieve the operating-margin percentage for a specific segment/year.

    Args:
        segment_id: Numeric identifier of the business segment.
        fiscal_year: Fiscal year of interest (e.g. 2013).

    Returns:
        Operating-margin expressed in percent (e.g. `18.4`).
    """
    return get_operating_margin(segment_id, fiscal_year)


@_make_tool
def get_net_sales_tool(segment_id: int, fiscal_year: int) -> float:
    """Return net-sales figure (in millions USD) for a segment and year.

    Args:
        segment_id: Numeric identifier of the business segment.
        fiscal_year: Fiscal year of interest.

    Returns:
        Net-sales amount in **millions** of USD.
    """
    return get_net_sales(segment_id, fiscal_year)


@_make_tool
def get_backlog_tool(segment_id: int, fiscal_year: int) -> float:
    """Return year-end backlog (in millions USD) for a segment/year pair.

    Args:
        segment_id: Numeric identifier of the business segment.
        fiscal_year: Fiscal year of interest.

    Returns:
        Backlog amount in **millions** of USD.
    """
    return get_backlog(segment_id, fiscal_year)


@_make_tool
def get_operating_margins_bulk_tool(segment_id: int, years: List[int]) -> List[float]:
    """Convenience helper that returns operating margins for several years.

    Args:
        segment_id: Numeric identifier of the business segment.
        years: List of fiscal years (e.g. `[2011, 2012, 2013]`).

    Returns:
        A list of operating margins (percent) corresponding to *years* in the
        same order.
    """
    return get_operating_margins_bulk(segment_id, years)


@_make_tool
def average_tool(values: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of a non-empty list of numbers.

    Args:
        values: Sequence of numbers.

    Returns:
        The average of *values*.
    """
    return average(values)


@_make_tool
def random_financial_tip_tool() -> str:
    """Return a random (and probably irrelevant) personal-finance tip.

    Returns:
        A human-readable string with a finance tip.
    """
    return random_financial_tip()

###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a `ToolCallingAgent` wired to all tools above.

    Args:
        model_name: Hugging Face / OpenAI chat-model identifier.
        api_key: API key for the underlying model provider (if required).
        api_base: Alternative API base URL (optional).

    Returns:
        A ready-to-use `ToolCallingAgent` instance.
    """
    tools = [
        list_business_segments_tool,
        get_segment_id_by_name_tool,
        list_fiscal_years_for_segment_tool,
        get_operating_margin_tool,
        get_net_sales_tool,
        get_backlog_tool,
        get_operating_margins_bulk_tool,
        average_tool,
        random_financial_tip_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
#                                  CLI                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point executed by the evaluation harness."""
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and execute conversation
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – final answer and verbose JSON trace
    Path(args.output).write_text(result.output.strip())

    # Convert result object (which may contain non-serialisable types) to JSON-friendly dict
    verbose_dict: Any = json.loads(json.dumps(result, default=str))
    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2))


if __name__ == "__main__":
    main()