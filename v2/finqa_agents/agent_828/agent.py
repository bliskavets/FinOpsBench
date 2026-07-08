import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (augmented tool-set) -------------------
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents is present
    list_equity_awards_by_company,
    get_total_fair_value,
    list_allocation_components,
    get_allocation_amount,
    compute_percentage,
    compute_percentage_points,
)

###############################################################################
# Wrapper helpers – expose the low-level fns with *rich* docstrings ###########
###############################################################################
# NOTE:  smolagents derives a JSON schema for each tool from *type hints* **and**
#        the function docstring.  The docstring therefore must contain an
#        "Args:" / "Returns:" section that documents every parameter.
###############################################################################

@_make_tool
def list_equity_awards_by_company_tool(company_ticker: str) -> List[str]:
    """Return the names of all equity-award programs for a company.

    Args:
        company_ticker: The company's stock-ticker symbol, e.g. ``"HFC"``.

    Returns:
        A list of award-name strings that belong to the specified company.
    """
    return list_equity_awards_by_company(company_ticker)


@_make_tool
def get_total_fair_value_tool(
    company_ticker: str, award_name: str, valuation_date: str
) -> float:
    """Return the *total* fair value (millions USD) for a specific valuation.

    Args:
        company_ticker: Stock-ticker symbol, e.g. ``"HFC"``.
        award_name: Exact award name, e.g. ``"Legacy Frontier Performance Share Units"``.
        valuation_date: Valuation date in ISO format, e.g. ``"2011-07-01"``.

    Returns:
        The valuation's total fair value expressed in millions of USD.
    """
    return get_total_fair_value(company_ticker, award_name, valuation_date)


@_make_tool
def list_allocation_components_tool(
    company_ticker: str, award_name: str, valuation_date: str
) -> Dict[str, float]:
    """Return a mapping of allocation component → amount (millions).

    Args:
        company_ticker: Stock-ticker symbol, e.g. ``"HFC"``.
        award_name: Exact equity-award name.
        valuation_date: Valuation date in ISO format (``YYYY-MM-DD``).

    Returns:
        Dictionary where *keys* are component descriptions (str) and *values*
        are amounts in millions of USD (float).
    """
    return list_allocation_components(company_ticker, award_name, valuation_date)


@_make_tool
def get_allocation_amount_tool(
    company_ticker: str,
    award_name: str,
    valuation_date: str,
    component_description: str,
) -> float:
    """Return one allocation amount (millions) for the specified component.

    Args:
        company_ticker: Stock-ticker symbol.
        award_name: Exact equity-award name.
        valuation_date: Valuation date in ISO format.
        component_description: Component label, e.g. ``"Post-merger services"``.

    Returns:
        Allocation amount in millions of USD that matches the component.
    """
    return get_allocation_amount(
        company_ticker, award_name, valuation_date, component_description
    )


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Convert *part/whole* into a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Number of decimal places to keep (default **1**).

    Returns:
        A human-readable percentage string, e.g. ``"84.9%"``.
    """
    return compute_percentage(part, whole, precision)


@_make_tool
def compute_percentage_points_tool(part: float, whole: float) -> float:
    """Return *part/whole* × 100 as a raw numeric value.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Numeric percentage value **without** the ``%`` sign (e.g. ``84.9``).
    """
    return compute_percentage_points(part, whole)

###############################################################################
# Agent-builder ###############################################################
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 10,
) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our wrappers."""

    tool_objects = [
        list_equity_awards_by_company_tool,
        get_total_fair_value_tool,
        list_allocation_components_tool,
        get_allocation_amount_tool,
        compute_percentage_tool,
        compute_percentage_points_tool,  # distraction tool – still exposed
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=max_steps,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point #############################################################
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (falls back to env OPENAI_API_KEY)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read prompt ----------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build + run agent -----------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key or os.getenv("OPENAI_API_KEY"),
        api_base=args.api_base or os.getenv("OPENAI_API_BASE"),
    )

    result = agent.run(system_prompt)
    final_answer: str = getattr(result, "output", str(result)).strip()
    messages: List[Any] = getattr(result, "messages", [])

    # 3️⃣  Persist outputs -------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    with open(args.output_verbose, "w", encoding="utf-8") as jf:
        json.dump({"output": final_answer, "messages": [str(m) for m in messages]}, jf, indent=2)


if __name__ == "__main__":
    main()
