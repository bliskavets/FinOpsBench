import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError("The 'smolagents' package is required. Install via `pip install smolagents`."
                      ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – we import the *real* implementations from
# tools_augmented.py but expose thin wrappers whose *names & doc-strings*
# match what the LLM sees in the system prompt.  The doc-strings MUST provide
# argument descriptions so that smolagents can auto-generate a JSON schema.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_all_fiscal_years as _get_all_fiscal_years,
    find_fiscal_year_id as _find_fiscal_year_id,
    list_financial_metrics as _list_financial_metrics,
    find_metric_id as _find_metric_id,
    get_metric_value as _get_metric_value,
    get_metric_value_by_name as _get_metric_value_by_name,
    calculate_percentage_change as _calculate_percentage_change,
    pretty_format_percentage as _pretty_format_percentage,
    # purely distractor utilities (included to mirror prompt)
    list_business_segments as _list_business_segments,
    get_segment_sales as _get_segment_sales,
    get_total_segment_sales as _get_total_segment_sales,
    calculate_absolute_change as _calculate_absolute_change,
    calculate_cagr as _calculate_cagr,
)

###############################################################################
# Tool wrappers (every parameter is documented ➜ required by smolagents)     #
###############################################################################


@_make_tool
def get_all_fiscal_years() -> List[int]:
    """Return every fiscal year that exists in the synthetic database.

    Returns:
        A list of fiscal years sorted in ascending order. Example: ``[2001, 2002, 2003]``.
    """
    return _get_all_fiscal_years()


@_make_tool
def find_fiscal_year_id(year: int) -> Optional[int]:
    """Map a calendar year to its internal surrogate identifier.

    Args:
        year: The calendar year you want to look up (e.g., ``2003``).
    Returns:
        An integer primary-key ID if the year exists, otherwise ``None``.
    """
    return _find_fiscal_year_id(year)


@_make_tool
def list_financial_metrics() -> List[str]:
    """List every recognised financial metric maintained in the DB.

    Returns:
        A list of metric names such as ``["net sales", "net income", ...]``.
    """
    return _list_financial_metrics()


@_make_tool
def find_metric_id(metric_name: str) -> Optional[int]:
    """Resolve a metric name (case-insensitive) to its internal ID.

    Args:
        metric_name: The financial metric to resolve, e.g., ``"net sales"``.
    Returns:
        The surrogate-key ID for the metric or ``None`` if not found.
    """
    return _find_metric_id(metric_name)


@_make_tool
def get_metric_value(fiscal_year_id: int, metric_id: int) -> Optional[float]:
    """Retrieve the numeric value (in millions) for a specific year/metric.

    Args:
        fiscal_year_id: Internal ID obtained from :func:`find_fiscal_year_id`.
        metric_id:       Internal ID obtained from :func:`find_metric_id`.
    Returns:
        The requested numeric value or ``None`` if that combination is absent.
    """
    return _get_metric_value(fiscal_year_id, metric_id)


@_make_tool
def get_metric_value_by_name(year: int, metric_name: str) -> Optional[float]:
    """Convenience wrapper that performs both look-ups (year ➜ ID, metric ➜ ID).

    Args:
        year:         Calendar year (e.g., ``2004``).
        metric_name:  Metric name (e.g., ``"net sales"``).
    Returns:
        The numeric value in millions or ``None`` if not available.
    """
    return _get_metric_value_by_name(year, metric_name)


@_make_tool
def calculate_percentage_change(base_value: float, new_value: float) -> float:
    """Compute ``((new_value − base_value) / base_value) × 100``.

    Args:
        base_value: The starting value (denominator).
        new_value:  The ending value (numerator component).
    Returns:
        The raw percentage change *without rounding*.
    """
    return _calculate_percentage_change(base_value, new_value)


@_make_tool
def pretty_format_percentage(value: float, decimals: int = 0) -> str:
    """Format a numeric percentage into a human-readable string.

    Args:
        value:     Raw percentage value, e.g., ``8.743``.
        decimals:  How many decimal places to keep after rounding.
    Returns:
        A string with a trailing percent sign, e.g., ``"9%"``.
    """
    return _pretty_format_percentage(value, decimals)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def list_business_segments() -> List[str]:
    """Return the list of corporate segments (primarily distracting info)."""
    return _list_business_segments()


@_make_tool
def get_segment_sales(segment_name: str, year: int) -> Optional[float]:
    """Retrieve sales for a single business segment and fiscal year.

    Args:
        segment_name: Segment name (case-insensitive), e.g., ``"Europe"``.
        year:         Calendar year.
    Returns:
        Segment-level sales value in millions or ``None`` if unavailable.
    """
    return _get_segment_sales(segment_name, year)


@_make_tool
def get_total_segment_sales(year: int) -> float:
    """Sum the sales of *all* segments for the specified fiscal year.

    Args:
        year: Calendar year.
    Returns:
        Total segment sales (in millions). If no segments exist the value is 0.
    """
    return _get_total_segment_sales(year)


@_make_tool
def calculate_absolute_change(base_value: float, new_value: float) -> float:
    """Return ``new_value − base_value`` (added as a distractor utility).

    Args:
        base_value: Starting value.
        new_value:  Ending value.
    Returns:
        The absolute change between the two numbers (could be negative).
    """
    return _calculate_absolute_change(base_value, new_value)


@_make_tool
def calculate_cagr(start_value: float, end_value: float, num_years: int) -> float:
    """Compute the Compound Annual Growth Rate (CAGR).

    Args:
        start_value: Starting value (must be positive).
        end_value:   Ending value.
        num_years:   Number of periods between the two values.
    Returns:
        CAGR percentage expressed as a float (e.g., ``7.2`` means 7.2%).
    """
    return _calculate_cagr(start_value, end_value, num_years)


###############################################################################
# Helper – build the ToolCallingAgent                                         #
###############################################################################

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure a smolagents ToolCallingAgent instance.

    Args:
        model_name: OpenAI chat model identifier.
        api_key:    OpenAI API key (if required by execution environment).
        api_base:   Optional alternate API base URL.
    Returns:
        A ready-to-run :class:`ToolCallingAgent` bound to our tool wrappers.
    """

    tools = [
        get_all_fiscal_years,
        find_fiscal_year_id,
        list_financial_metrics,
        find_metric_id,
        get_metric_value,
        get_metric_value_by_name,
        calculate_percentage_change,
        pretty_format_percentage,
        list_business_segments,
        get_segment_sales,
        get_total_segment_sales,
        calculate_absolute_change,
        calculate_cagr,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # rich logging for debug
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent & persist results -------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use via OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer: str = result.output.strip()

    # 3️⃣  Persist plain answer & verbose trace
    Path(args.output).write_text(answer, encoding="utf-8")

    verbose_payload = {
        "answer": answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
