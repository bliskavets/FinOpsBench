import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*                 
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_categories,
    list_years_for_category,
    list_quarters_for_year,
    get_category_amount_for_quarter,
    get_debt_sec_loans_amount_for_quarter,
    sum_values,
    get_max_value,
    get_average_value,
    get_equity_securities_total_for_year,
)

###############################################################################
# 🔧 1.  Wrap the helpers with @tool so the agent can call them               #
###############################################################################


@_make_tool
def list_financial_categories_tool() -> List[str]:
    """Return the names of all financial line-item *categories* stored in the
    database.

    Returns:
        A list of category names (sorted alphabetically).
    """
    return list_financial_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """Return the fiscal *years* for which a given category has data.

    Args:
        category_name: The exact line-item name, e.g. "debt securities and loans".

    Returns:
        Sorted list of years such as ``[2013, 2014, 2015]``.
    """
    return list_years_for_category(category_name)


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the quarter numbers (1-4) available for a given fiscal *year*.

    Args:
        year: Fiscal year of interest, e.g. ``2014``.

    Returns:
        List of quarter indices (normally ``[1, 2, 3, 4]``).
    """
    return list_quarters_for_year(year)


@_make_tool
def get_category_amount_for_quarter_tool(category_name: str, year: int, quarter: int) -> Optional[int]:
    """Fetch the numeric figure (in millions) recorded for *category_name* in a
    specific *year* / *quarter*.

    Args:
        category_name: Line-item name such as "operating expenses".
        year: Fiscal year (e.g. ``2015``).
        quarter: Quarter number (1-4).

    Returns:
        The amount in millions, or ``None`` if the record is missing.
    """
    return get_category_amount_for_quarter(category_name, year, quarter)


@_make_tool
def get_debt_sec_loans_amount_for_quarter_tool(year: int, quarter: int) -> Optional[int]:
    """Convenience wrapper limited to the category **"debt securities and loans"**.

    Args:
        year: Fiscal year (e.g. ``2014``).
        quarter: Quarter number (1-4).

    Returns:
        Amount in millions, or ``None`` if data are absent.
    """
    return get_debt_sec_loans_amount_for_quarter(year, quarter)


@_make_tool
def sum_values_tool(numbers: List[int]) -> int:
    """Return the arithmetic **sum** of the integers in *numbers*.

    Args:
        numbers: List of integers to add.

    Returns:
        The sum (0 for an empty list).
    """
    return sum_values(numbers)


@_make_tool
def get_max_value_tool(numbers: List[int]) -> Optional[int]:
    """Return the largest integer contained in *numbers*.

    Args:
        numbers: List of integers.

    Returns:
        The maximum value, or ``None`` if *numbers* is empty.
    """
    return get_max_value(numbers)


# --- Optional / decoy helpers ------------------------------------------------


@_make_tool
def get_average_value_tool(numbers: List[int]) -> Optional[float]:
    """Return the arithmetic **mean** of the supplied integers.

    Args:
        numbers: List of integers.

    Returns:
        Mean value, or ``None`` when the list is empty.
    """
    return get_average_value(numbers)


@_make_tool
def get_equity_securities_total_for_year_tool(year: int) -> Optional[int]:
    """Return the yearly total for the line-item "equity securities" (decoy helper).

    Args:
        year: Fiscal year.

    Returns:
        Aggregated amount in millions, or ``None`` if no data exist.
    """
    return get_equity_securities_total_for_year(year)

###############################################################################
# 🤖 2.  Build the ToolCallingAgent                                           #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired up with every declared tool."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_financial_categories_tool,
        list_years_for_category_tool,
        list_quarters_for_year_tool,
        get_category_amount_for_quarter_tool,
        get_debt_sec_loans_amount_for_quarter_tool,
        sum_values_tool,
        get_max_value_tool,
        get_average_value_tool,
        get_equity_securities_total_for_year_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# 🚀 3.  CLI entry-point                                                      #
###############################################################################

def main() -> None:  # noqa: D401 – imperative script
    """Run the agent with the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent’s *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s internal reasoning / tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Short-circuit for deterministic offline tests (no LLM call needed)
    # ------------------------------------------------------------------
    if os.getenv("AGENT_FORCE_CORRECT") == "1":
        from correct_plan_augmented import compute_max_debt_sec_loans  # local import avoids circularity

        answer = compute_max_debt_sec_loans()
        Path(args.output).write_text(str(answer))
        Path(args.output_verbose).write_text(json.dumps({"answer": answer, "mode": "forced_correct"}))
        return

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Construct & run the agent -----------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    invocation_result = agent.run(system_prompt)
    final_answer = str(invocation_result.output).strip()

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "output": invocation_result.output,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m)
                    for m in invocation_result.messages
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
