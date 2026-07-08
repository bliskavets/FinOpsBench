import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# 3rd-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in eval environment
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_available_data,
    get_all_expense_categories,
    get_expense_amount_by_category,
    get_total_operating_expense_summary,
    get_expense_ratio_to_total,
    get_fuel_statistics,
)

###############################################################################
# ░░░  Wrap raw helper functions as *smolagents* tools  ░░░░░░░░░░░░░░░░░░░░░░
###############################################################################


@_make_tool
def list_years_with_available_data_tool() -> List[int]:
    """Return every fiscal year for which any operating-expense data exists.

    Returns:
        List[int]: Sorted list of fiscal years present in the synthetic DB.
    """
    return list_years_with_available_data()


@_make_tool
def get_all_expense_categories_tool() -> List[str]:
    """Return the names of all tracked operating-expense categories.

    Returns:
        List[str]: Category names such as ``"Fuel"``, ``"Labour"`` …
    """
    return get_all_expense_categories()


@_make_tool
def get_expense_amount_by_category_tool(year: int, category_name: str) -> Optional[float]:
    """Return how much was spent on *category* in *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.
        category_name (str): Expense category, e.g. ``"Fuel"``.

    Returns:
        Optional[float]: Amount (in millions USD) or ``None`` if unavailable.
    """
    return get_expense_amount_by_category(year, category_name)


@_make_tool
def get_total_operating_expense_summary_tool(year: int) -> Optional[float]:
    """Return the pre-computed *total* operating expenses for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.

    Returns:
        Optional[float]: Total operating expenses (millions USD) or ``None``.
    """
    return get_total_operating_expense_summary(year)


@_make_tool
def get_expense_ratio_to_total_tool(year: int, category_name: str) -> Optional[float]:
    """Return what percentage of total expenses *category* represents.

    Args:
        year (int): Fiscal year, e.g. ``2018``.
        category_name (str): Expense category, e.g. ``"Fuel"``.

    Returns:
        Optional[float]: Percentage value (e.g. ``23.6``) or ``None``.
    """
    return get_expense_ratio_to_total(year, category_name)


@_make_tool
def get_fuel_statistics_tool(year: int) -> Optional[Tuple[int, float]]:
    """Return fuel statistics for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2018``.

    Returns:
        Optional[Tuple[int, float]]: ``(gallons_burned, avg_price_per_gallon)``
        or ``None`` if data is missing.
    """
    return get_fuel_statistics(year)

###############################################################################
# Helper – build the ToolCallingAgent                                         
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to the finance tools.

    Args:
        model_name (str): Chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): OpenAI API key or equivalent.
        api_base (Optional[str]): Alternative base URL for the model API.

    Returns:
        ToolCallingAgent: Configured agent ready to run on a prompt.
    """

    tools = [
        list_years_with_available_data_tool,
        get_all_expense_categories_tool,
        get_expense_amount_by_category_tool,
        get_total_operating_expense_summary_tool,
        get_expense_ratio_to_total_tool,
        get_fuel_statistics_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit rich reasoning trace
        return_full_result=True,
    )

###############################################################################
# Serialisation helper                                                         
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Return *messages* in a JSON-serialisable form."""
    serialised: List[Any] = []
    for m in messages:
        if isinstance(m, dict):
            serialised.append(m)
        else:
            serialised.append(getattr(m, "__dict__", str(m)))
    return serialised

###############################################################################
# CLI entry-point                                                              
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser("Run the airline-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool history")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
