import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_factors_by_keywords,
    get_factor_description,
    get_fiscal_years_with_factors,
    get_after_tax_earnings,
    get_previous_fiscal_year,
    calculate_percentage_change,
    get_quarterly_net_sales,
    get_other_metric,
    list_metrics_for_year,
    list_all_factors,
)

###############################################################################
#                           Tool wrappers for LLM                            #
###############################################################################
# NOTE:  The `@tool` decorator from *smolagents* parses docstrings to build a
# JSON schema.  Every argument **must** be documented, otherwise an exception
# is raised (this is exactly what happened in the previous run).  The docstring
# style below follows Google-style formatting and documents both *Args* and
# *Returns* sections for each wrapper.
###############################################################################


@_make_tool
def search_factors_by_keywords_tool(keywords: List[str]) -> List[int]:
    """Locate factor_id(s) whose narrative description contains **all** of the
    supplied keywords (case-insensitive substring match).

    Args:
        keywords: A list of keywords that must each appear somewhere in the
            factor description (comparison is case-insensitive).

    Returns:
        A list of integer `factor_id`s whose descriptions include every supplied
        keyword.  The list will be empty if no factor matches the criteria.
    """
    return search_factors_by_keywords(keywords)


@_make_tool
def get_factor_description_tool(factor_id: int) -> Optional[str]:
    """Return the textual description attached to a given *factor_id*.

    Args:
        factor_id: The identifier returned by ``search_factors_by_keywords`` or
            ``list_all_factors``.

    Returns:
        The narrative description string if the factor exists, otherwise ``None``.
    """
    return get_factor_description(factor_id)


@_make_tool
def get_fiscal_years_with_factors_tool(
    factor_ids: List[int], match_all: bool = True
) -> List[int]:
    """Retrieve fiscal years that are linked with the specified factor(s).

    Args:
        factor_ids: One or more factor identifiers.
        match_all: If ``True`` (default) the returned fiscal years must be
            associated with *every* factor in ``factor_ids`` (set intersection).
            If ``False`` the function returns fiscal years linked with *any* of
            the factors (set union).

    Returns:
        A list of fiscal-year integers sorted in ascending order.
    """
    years = get_fiscal_years_with_factors(factor_ids, match_all)
    return sorted(years)


@_make_tool
def get_after_tax_earnings_tool(fiscal_year: int) -> Optional[float]:
    """Fetch the joint-venture after-tax earnings for a given fiscal year.

    Args:
        fiscal_year: The year for which to retrieve earnings (e.g., 2014).

    Returns:
        Earnings expressed in millions of USD, or ``None`` if the year is absent.
    """
    return get_after_tax_earnings(fiscal_year)


@_make_tool
def get_previous_fiscal_year_tool(fiscal_year: int) -> Optional[int]:
    """Return the fiscal year immediately preceding *fiscal_year*, if present.

    Args:
        fiscal_year: The reference fiscal year (e.g., 2014).

    Returns:
        The previous fiscal year (e.g., 2013) if it exists in the database;
        otherwise ``None``.
    """
    return get_previous_fiscal_year(fiscal_year)


@_make_tool
def calculate_percentage_change_tool(current_value: float, previous_value: float) -> float:
    """Compute the percentage change from *previous_value* to *current_value*.

    Args:
        current_value: The newer numeric value.
        previous_value: The older numeric value that serves as the base.

    Returns:
        The percentage change calculated as ``(current - previous) / previous * 100``.
        A negative result indicates a reduction.
    """
    return calculate_percentage_change(current_value, previous_value)

###############################################################################
#              Supplementary / distraction tool wrappers (noise)             #
###############################################################################


@_make_tool
def get_quarterly_net_sales_tool(fiscal_year: int, quarter: int) -> Optional[float]:
    """Return *net sales* (USD millions) for a given year and calendar quarter.

    Args:
        fiscal_year: Fiscal year (e.g., 2015).
        quarter: Quarter number (1-4).

    Returns:
        Net sales in millions of USD, or ``None`` if no data is stored for the
        combination supplied.
    """
    return get_quarterly_net_sales(fiscal_year, quarter)


@_make_tool
def get_other_metric_tool(fiscal_year: int, metric_name: str) -> Optional[float]:
    """Fetch a miscellaneous financial metric for *fiscal_year*.

    Args:
        fiscal_year: The fiscal year of interest.
        metric_name: Name of the metric, e.g., ``"sg&a_expense_million"``.

    Returns:
        The metric value as a float, or ``None`` if unavailable.
    """
    return get_other_metric(fiscal_year, metric_name)


@_make_tool
def list_metrics_for_year_tool(fiscal_year: int) -> List[str]:
    """List all miscellaneous metric names recorded for *fiscal_year*.

    Args:
        fiscal_year: The fiscal year for which to list metric names.

    Returns:
        A list of metric name strings.
    """
    return list_metrics_for_year(fiscal_year)


@_make_tool
def list_all_factors_tool() -> List[Tuple[int, str]]:
    """Return the full catalogue of factors available in the database.

    Args:
        None

    Returns:
        A list of ``(factor_id, description)`` tuples.
    """
    return list_all_factors()

###############################################################################
#                        Assemble the Tool-calling Agent                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to every tool wrapper defined above.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: OpenAI API key (optional – env var fallback supported).
        api_base: Alternative API base URL (optional).

    Returns:
        An initialised ``ToolCallingAgent`` ready for inference.
    """

    # All tool objects exposed to the LLM
    tool_objs = [
        search_factors_by_keywords_tool,
        get_factor_description_tool,
        get_fiscal_years_with_factors_tool,
        get_after_tax_earnings_tool,
        get_previous_fiscal_year_tool,
        calculate_percentage_change_tool,
        # distractors
        get_quarterly_net_sales_tool,
        get_other_metric_tool,
        list_metrics_for_year_tool,
        list_all_factors_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # plenty of room for multi-hop reasoning
        verbosity_level=20,    # include chain-of-thought in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
#                                   CLI                                      #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent (augmented env)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (falls back to env var if unset)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL override (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
