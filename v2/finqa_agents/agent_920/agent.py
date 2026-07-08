import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *augmented* domain-specific helper functions that talk to SQLite
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_percentage_change as _compute_percentage_change,
    get_aro_amount as _get_aro_amount,
    get_aro_amounts_for_year as _get_aro_amounts_for_year,
    list_available_fiscal_years as _list_available_fiscal_years,
    list_liability_categories as _list_liability_categories,  # distraction
    list_reference_points as _list_reference_points,
    list_versions_for_year as _list_versions_for_year,
    get_other_liability_amount as _get_other_liability_amount,  # distraction
)

###############################################################################
# 1️⃣  Wrap every helper in a *Tool* object with a fully-specified docstring
###############################################################################


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:  # noqa: D401
    """Return the percentage change from *start_value* to *end_value*.

    Args:
        start_value: The value at the beginning of the period.
        end_value:   The value at the end of the period.

    Returns:
        A floating-point number representing ``(end_value − start_value) / start_value × 100``.
        A negative result therefore indicates a decrease.
    """
    return _compute_percentage_change(start_value, end_value)


@_make_tool
def get_aro_amount_tool(year: int, reference_point: str, version: str) -> float:  # noqa: D401
    """Retrieve a single Asset-Retirement-Obligation (ARO) balance.

    Args:
        year:            Fiscal year to query (e.g. 2008).
        reference_point: Either ``"SOY"`` (start-of-year) or ``"EOY"`` (end-of-year).
        version:         Data version such as ``"audited"`` or ``"prelim"``.

    Returns:
        The ARO balance in millions of USD.
    """
    return _get_aro_amount(year, reference_point, version)


@_make_tool
def get_aro_amounts_for_year_tool(year: int, version: str) -> dict:  # noqa: D401
    """Return both SOY and EOY ARO balances for *year* / *version*.

    Args:
        year:    Fiscal year of interest.
        version: Data version (e.g. ``"audited"``).

    Returns:
        A mapping ``{"SOY": value, "EOY": value}`` where the values are
        expressed in millions of USD.
    """
    return _get_aro_amounts_for_year(year, version)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:  # noqa: D401
    """List every fiscal year that contains *any* ARO data.

    Returns:
        A list of integers (e.g. ``[2007, 2008, 2009]``).
    """
    return _list_available_fiscal_years()


@_make_tool
def list_liability_categories_tool() -> List[str]:  # noqa: D401
    """Return the names of *other* liability categories (distraction tool).

    This information is not required to answer the current ARO question but is
    provided to increase the search space for an autonomous agent.

    Returns:
        A list of liability-category names.
    """
    return _list_liability_categories()


@_make_tool
def list_reference_points_tool(year: int, version: str) -> List[str]:  # noqa: D401
    """List reference points available for the given (year, version) tuple.

    Args:
        year:    Fiscal year to examine.
        version: Data version string (case-insensitive).

    Returns:
        A list of reference-point codes, e.g. ``["SOY", "EOY"]``.
    """
    return _list_reference_points(year, version)


@_make_tool
def list_versions_for_year_tool(year: int) -> List[str]:  # noqa: D401
    """Return every data *version* (audited, prelim, …) stored for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of version names.
    """
    return _list_versions_for_year(year)


@_make_tool
def get_other_liability_amount_tool(year: int, category: str, reference_point: str) -> float:  # noqa: D401
    """Retrieve balances for other (non-ARO) liabilities – purely for noise.

    Args:
        year:            Fiscal year to query.
        category:        Name of the liability category.
        reference_point: Either ``"SOY"`` or ``"EOY"``.

    Returns:
        The requested balance in millions of USD.
    """
    return _get_other_liability_amount(year, category, reference_point)

###############################################################################
# 2️⃣  Helper to build the agent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired up to all finance-domain tools."""

    tool_objs: List[Tool] = [
        compute_percentage_change_tool,
        get_aro_amount_tool,
        get_aro_amounts_for_year_tool,
        list_available_fiscal_years_tool,
        list_liability_categories_tool,       # intentionally distracting
        list_reference_points_tool,
        list_versions_for_year_tool,
        get_other_liability_amount_tool,      # intentionally distracting
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,            # generous reasoning budget
        verbosity_level=20,      # include tool-call logs in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-reasoning LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's **final answer**")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the OpenAI chat model")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – can also come from env)")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for OpenAI-compatible API")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # ``agent_result`` is a smolagents.AgentRunResult → .output = final answer
    final_answer: str = agent_result.output.strip()

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": agent_result.messages,  # may include tool-call dicts
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()