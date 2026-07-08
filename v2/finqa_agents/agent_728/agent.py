"""agent.py
--------------------------------------------------
Wrapper that turns the domain-specific helpers from ``tools_augmented.py``
into JSON-schema aware *smolagents* tools.  The LLM will decide which tools
it needs to call – no problem-specific logic lives here.

The previous version crashed because the docstrings of some wrapped
functions did **not** document their parameters, which the smolagents
library requires in order to generate JSON schemas.  This rewrite fixes
that issue by adding explicit *Args* / *Returns* sections to every public
wrapper.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# 3rd-party dependencies -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – handled at runtime
    raise ImportError(
        "The 'smolagents' package is required to run the agent.  Install it "
        "with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset) --------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    list_plan_categories,
    list_available_years_for_plan,
    get_expense_for_plan_year,
    sum_expenses_for_plan_between_years,
    list_years_and_amounts_by_category,
    get_currency_for_plan,
)

###############################################################################
#                      Wrapper functions (exposed tools)                      #
###############################################################################

@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return the names of every benefit plan stored in the database.

    Returns:
        A list of plan names (strings) sorted alphabetically.
    """
    return list_all_plan_names()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Translate a human-readable plan name into its internal identifier.

    Args:
        plan_name: The exact plan name as returned by
            ``list_all_plan_names_tool``.

    Returns:
        The integer *plan_id* primary key for that plan.
    """
    return get_plan_id_by_name(plan_name)


@_make_tool
def list_plan_categories_tool() -> List[str]:
    """List the distinct *category* labels used to classify benefit plans.

    Returns:
        A list of category strings such as ``["supplemental", "legacy", ...]``.
    """
    return list_plan_categories()


@_make_tool
def list_available_years_for_plan_tool(plan_id: int) -> List[int]:
    """Return the years for which expense data exists for a given plan.

    Args:
        plan_id: The numeric identifier obtained from
            ``get_plan_id_by_name_tool``.

    Returns:
        A list of integer years in ascending order.
    """
    return list_available_years_for_plan(plan_id)


@_make_tool
def get_expense_for_plan_year_tool(plan_id: int, year: int) -> float:
    """Retrieve a plan's expense amount for a specific year.

    Args:
        plan_id: Internal identifier of the plan.
        year:    Calendar year whose expense amount is requested.

    Returns:
        The expense expressed in *millions* of USD (float).
    """
    return get_expense_for_plan_year(plan_id, year)


@_make_tool
def sum_expenses_for_plan_between_years_tool(plan_id: int, start_year: int, end_year: int) -> float:
    """Return the total expenses for a plan across an inclusive year range.

    Args:
        plan_id:    Internal identifier of the plan.
        start_year: First year in the range (inclusive).
        end_year:   Last year in the range (inclusive).

    Returns:
        Sum of expenses over the specified period (float, millions USD).
    """
    return sum_expenses_for_plan_between_years(plan_id, start_year, end_year)


@_make_tool
def list_years_and_amounts_by_category_tool(category: str) -> List[Tuple[int, float]]:
    """Return (year, amount) tuples for every plan within a category.

    Args:
        category: Category label such as "supplemental" or "legacy".

    Returns:
        A list of ``(year, amount_million)`` tuples.
    """
    return list_years_and_amounts_by_category(category)


@_make_tool
def get_currency_for_plan_tool(plan_id: int) -> str:
    """Return the ISO currency code associated with a plan.

    Args:
        plan_id: Internal identifier of the plan.

    Returns:
        Currency code (e.g., "USD").
    """
    return get_currency_for_plan(plan_id)

###############################################################################
#                        Agent-builder convenience fn                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired to all public tools.

    Args:
        model_name: OpenAI chat-model name (default: gpt-3.5-turbo-0613).
        api_key:    API key if required by the execution environment.
        api_base:   Alternative base URL for the OpenAI-compatible endpoint.

    Returns:
        A fully-configured ``ToolCallingAgent`` instance.
    """
    tool_objs: List[Tool] = [
        list_all_plan_names_tool,
        get_plan_id_by_name_tool,
        list_plan_categories_tool,
        list_available_years_for_plan_tool,
        get_expense_for_plan_year_tool,
        sum_expenses_for_plan_between_years_tool,
        list_years_and_amounts_by_category_tool,
        get_currency_for_plan_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                 CLI entry                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (OpenAI naming convention).")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required).")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API endpoint (optional).")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],  # ensure JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
