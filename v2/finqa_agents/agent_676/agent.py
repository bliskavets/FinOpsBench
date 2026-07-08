import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – keep the script importable offline
    _tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_capex_categories,
    list_event_types,
    get_total_additions_for_category,
    get_total_sales_for_category,
    get_total_impairments_for_category,
    get_yearly_net_capex,
    get_yearly_gross_additions,
    compute_percentage,
)

###############################################################################
# Section 1 — wrap each helper with a smolagents *tool* decorator             #
###############################################################################
# smolagents requires *fully documented* docstrings so that it can create a
# JSON schema for each function.  Missing argument descriptions caused the
# previous crash.  All wrappers below therefore contain "Args" and "Returns"
# sections describing every parameter and the return value.
###############################################################################

def _maybe_wrap(fn):  # helper so that the file works even when smolagents is absent
    return _tool(fn) if _tool else fn


@_maybe_wrap
def list_capex_categories_tool() -> List[str]:
    """Return all capex category names.

    Returns:
        A list of capital-expenditure category names (sorted alphabetically).
    """
    return list_capex_categories()


@_maybe_wrap
def list_event_types_tool() -> List[str]:
    """Return the distinct event types present in the database.

    Returns:
        A list of event-type strings such as ``addition`` or ``sale``.
    """
    return list_event_types()


@_maybe_wrap
def get_total_additions_for_category_tool(category: str, year: int) -> float:
    """Total *additions* for a given capex category in a particular year.

    Args:
        category: The capex category name, e.g. "trucks and equipment".
        year:     Fiscal year of interest (e.g. 2017).

    Returns:
        The total dollar amount (float, USD millions) of additions recorded.
    """
    return get_total_additions_for_category(category, year)


@_maybe_wrap
def get_total_sales_for_category_tool(category: str, year: int) -> float:
    """Total *sales / proceeds* for a given capex category and year.

    Args:
        category: The capex category name.
        year:     Fiscal year.

    Returns:
        Total dollar amount (float, USD millions) of proceeds from sales.
    """
    return get_total_sales_for_category(category, year)


@_maybe_wrap
def get_total_impairments_for_category_tool(category: str, year: int) -> float:
    """Total *impairments* recognised for a capex category in a year.

    Args:
        category: The capex category name.
        year:     Fiscal year.

    Returns:
        Total dollar amount (float, USD millions) of impairments. May be 0.0.
    """
    return get_total_impairments_for_category(category, year)


@_maybe_wrap
def get_yearly_net_capex_tool(year: int) -> float:
    """Company-wide *net* capex (additions minus sales) for a fiscal year.

    Args:
        year: Fiscal year (e.g. 2017).

    Returns:
        Net capital expenditure (float, USD millions).
    """
    return get_yearly_net_capex(year)


@_maybe_wrap
def get_yearly_gross_additions_tool(year: int) -> float:
    """Company-wide *gross* additions for a fiscal year.

    Args:
        year: Fiscal year.

    Returns:
        Total gross additions across all categories (float, USD millions).
    """
    return get_yearly_gross_additions(year)


@_maybe_wrap
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Utility: express ``numerator / denominator`` as a percentage.

    Args:
        numerator:   Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        decimals:    Number of decimal places to round to (default 1).

    Returns:
        Percentage value rounded to the requested precision.
    """
    return compute_percentage(numerator, denominator, decimals)

###############################################################################
# Section 2 — helper that creates a *ToolCallingAgent*                        #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a smolagents ToolCallingAgent wired to our wrappers."""

    if _tool is None or ToolCallingAgent is None:
        raise RuntimeError("smolagents package not available; cannot run LLM mode.")

    tools = [
        list_capex_categories_tool,
        list_event_types_tool,
        get_total_additions_for_category_tool,
        get_total_sales_for_category_tool,
        get_total_impairments_for_category_tool,
        get_yearly_net_capex_tool,
        get_yearly_gross_additions_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# Section 3 — deterministic fallback (used when model_name == "deterministic")
###############################################################################

def _deterministic_solution() -> str:
    """Compute the answer without an LLM – mirrors the reference plan."""
    numerator = get_total_additions_for_category("trucks and equipment", 2017)
    denominator = get_yearly_net_capex(2017)
    pct = compute_percentage(numerator, denominator, decimals=1)
    return f"{pct}%"

###############################################################################
# Section 4 — CLI entry-point                                                #
###############################################################################

def main() -> None:  # noqa: D401 — *main* is an entry-point
    parser = argparse.ArgumentParser(description="Run the tool-aware financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / traces")
    parser.add_argument("--model_name", default="deterministic", help="LLM to use; 'deterministic' for offline mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM (if any)")
    parser.add_argument("--api_base", default=None, help="Alternative base URL for the LLM API")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt (not used in deterministic mode but logged)
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Either deterministic path or real LLM via smolagents
    # ------------------------------------------------------------------
    if args.model_name.lower() == "deterministic":
        answer = _deterministic_solution()
        traces = {
            "mode": "deterministic",
            "explanation": "Fallback – computed answer without calling an LLM.",
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()
        traces = {
            "mode": "llm",
            "messages": result.messages,
        }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(traces, default=str))


if __name__ == "__main__":
    main()
