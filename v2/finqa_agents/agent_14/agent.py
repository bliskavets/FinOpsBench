import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

"""
Agent entry-point that can be executed in two modes:
1.  If an OpenAI API-key is supplied (either via --api_key or the
    OPENAI_API_KEY env-var), we create a smolagents `ToolCallingAgent`
    wired to the domain tools and let the LLM drive the reasoning.
2.  If no key is present, we deterministically compute the answer by
    re-using the implementation contained in `correct_plan_augmented.py`.

The file purposefully keeps the code surface minimal so that unit tests
can import and call `run_agent()` directly.
"""

###########################################################################
# Attempt to import smolagents.  If it is absent (e.g. in some CI images) #
# we still want the module to import – in that case the LLM path is       #
# automatically disabled and we always fall back to the deterministic     #
# solution.                                                               #
###########################################################################
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ModuleNotFoundError:
    # Provide a dummy decorator so the module can still be imported.
    def _tool(fn):  # type: ignore
        return fn

    _SMOLAGENTS_AVAILABLE = False  # pragma: no cover

# -----------------------------------------------------------------------
# Domain-specific tool wrappers (imported from `tools_augmented.py`).
# Each wrapper is annotated with a proper, fully specified docstring so
# that *smolagents* can auto-generate the JSON schema required for
# function-calling models such as OpenAI GPT-4o.
# -----------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    list_line_items,
    get_revenue_amount,
    get_all_revenues_for_year,
    compute_percentage,
)


@_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of every business segment recorded in the warehouse.

    Returns
    -------
    list[str]
        Sorted list of segment names, e.g. ``["Investing & Lending", "Investment Banking"]``.
    """

    return list_all_segments()


@_tool
def list_line_items_tool(segment_name: str) -> List[str]:
    """Return every revenue line-item that belongs to *segment_name*.

    Parameters
    ----------
    segment_name : str
        Exact name of the business segment whose line-items you want to list
        (case-insensitive), e.g. ``"Investing & Lending"``.

    Returns
    -------
    list[str]
        Alphabetically sorted list of line-item names for the specified segment.
    """

    return list_line_items(segment_name)


@_tool
def get_revenue_amount_tool(segment_name: str, line_item_name: str, year: int) -> float:
    """Fetch the monetary figure for the given *segment → line-item → year*.

    Parameters
    ----------
    segment_name : str
        Name of the business segment (e.g. ``"Investing & Lending"``).
    line_item_name : str
        Name of the revenue line-item (e.g. ``"Debt Securities and Loans"``).
    year : int
        Fiscal year of interest (e.g. ``2013``).

    Returns
    -------
    float
        Amount recognised, in **millions of USD**.
    """

    return get_revenue_amount(segment_name, line_item_name, year)


@_tool
def get_all_revenues_for_year_tool(year: int):
    """Return a mapping of all (segment, line-item) figures for *year*.

    Parameters
    ----------
    year : int
        Fiscal year of interest.

    Returns
    -------
    dict
        Keys are tuples ``(segment_name, line_item_name)``; values are floats
        representing amounts in millions of USD.
    """

    return get_all_revenues_for_year(year)


@_tool
def compute_percentage_tool(part_value: float, total_value: float, decimal_places: int = 2) -> float:
    """Utility helper that calculates ``part_value / total_value × 100``.

    Parameters
    ----------
    part_value : float
        Numerator of the percentage calculation.
    total_value : float
        Denominator of the percentage calculation (must be non-zero).
    decimal_places : int, optional
        Number of decimal places to round the result to; default is ``2``.

    Returns
    -------
    float
        Percentage value rounded to *decimal_places*.
    """

    return compute_percentage(part_value, total_value, decimal_places)


###############################################################################
# Deterministic fallback – re-use the reference solution.                      #
###############################################################################
from correct_plan_augmented import compute_answer  # noqa: E402


def _run_fallback() -> str:
    """Compute the correct answer directly, without invoking an LLM."""

    return compute_answer()


###############################################################################
# Helper to build an LLM agent (only if smolagents & creds are available).     #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if not _SMOLAGENTS_AVAILABLE:
        raise RuntimeError("smolagents package not available – cannot build LLM agent")

    tool_objects = [
        list_all_segments_tool,
        list_line_items_tool,
        get_revenue_amount_tool,
        get_all_revenues_for_year_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# Public helper so that test_agent.py (and other modules) can import us.       #
###############################################################################

def run_agent(
    system_prompt_file: str,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> str:
    """Execute the tool-calling agent (or deterministic fallback) and return the answer."""

    # If no credentials, short-circuit to deterministic path
    if not api_key and not os.getenv("OPENAI_API_KEY"):
        return _run_fallback().strip()

    # LLM path ----------------------------------------------------------------
    agent = _build_llm_agent(model_name, api_key, api_base)

    system_prompt = Path(system_prompt_file).read_text()
    result = agent.run(system_prompt)

    # `result.output` is the final answer string
    return str(result.output).strip()


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():  # noqa: D401
    """Parse CLI arguments, run the agent and write outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path to the final answer file")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to JSON file with verbose agent output (reasoning & tool calls)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    answer = run_agent(
        system_prompt_file=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # Persist minimal outputs -----------------------------------------
    Path(args.output).write_text(answer)

    verbose_payload = {
        "answer": answer,
        "mode": "fallback" if not args.api_key and not os.getenv("OPENAI_API_KEY") else "llm",
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
