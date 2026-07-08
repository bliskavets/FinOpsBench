import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluator environment guarantees presence
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – tools we created in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_category_id,
    get_hedge_value_millions,
    sum_numbers,
    percentage,
    list_categories_by_portfolio_group,
    get_total_counterparty_exposure,
    get_random_hedge_adjustment,
)

###############################################################################
#   ⚙️  Tool wrappers – Each function is exposed to the LLM via @tool decorator
###############################################################################

@_tool
def get_year_id_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return the internal identifier (primary-key) for a fiscal year.

    Args:
        fiscal_year: Four-digit calendar year (e.g. ``2013``).

    Returns:
        Integer ID that represents the year inside the database schema.
    """
    return get_year_id(fiscal_year)


@_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a hedge category.

    Args:
        category_name: Full textual name of the hedge category, case-insensitive
            (e.g. ``"cva and hedges of cva"``).

    Returns:
        Integer ID that maps to the row in the ``hedge_categories`` table.
    """
    return get_category_id(category_name)


@_tool
def get_hedge_value_millions_tool(year_id: int, category_id: int) -> float:  # noqa: D401
    """Fetch the hedge value (in millions) for a given year & category IDs.

    Args:
        year_id: Primary-key obtained from :pyfunc:`get_year_id_tool`.
        category_id: Primary-key obtained from :pyfunc:`get_category_id_tool`.

    Returns:
        Hedge gain / loss in *millions* of USD (negative values possible).
    """
    return get_hedge_value_millions(year_id, category_id)


@_tool
def sum_numbers_tool(numbers: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of the provided numbers.

    Args:
        numbers: A list of floating-point values to add together.

    Returns:
        The numeric sum of ``numbers``.
    """
    return sum_numbers(numbers)


@_tool
def percentage_tool(part: float, whole: float, absolute: bool = True) -> float:  # noqa: D401
    """Compute what percentage *part* represents of *whole*.

    Args:
        part: Numerator in the percentage calculation.
        whole: Denominator in the percentage calculation.
        absolute: When *True* (default) the calculation uses absolute values,
            ignoring sign – useful for gain/loss figures.

    Returns:
        Percentage value expressed as a floating-point number (e.g. ``48.0``).
    """
    return percentage(part, whole, absolute)


# ---------- Supplementary / distraction tools (still exposed) ---------------

@_tool
def list_categories_by_portfolio_group_tool(group: str) -> List[str]:  # noqa: D401
    """List hedge categories that belong to a given portfolio group.

    Args:
        group: Portfolio group name (e.g. ``"credit"`` or ``"market"``).

    Returns:
        List of category names in that portfolio group.
    """
    return list_categories_by_portfolio_group(group)


@_tool
def get_total_counterparty_exposure_tool() -> float:  # noqa: D401
    """Return aggregate exposure across all counterparties (decoy information)."""
    return get_total_counterparty_exposure()


@_tool
def get_random_hedge_adjustment_tool(value_id: int) -> float:  # noqa: D401
    """Return an accounting adjustment tied to a hedge value (irrelevant).

    Args:
        value_id: Primary-key from the ``hedge_values`` table.

    Returns:
        Random adjustment amount in millions of USD.
    """
    return get_random_hedge_adjustment(value_id)


###############################################################################
#                    🧠  Build and run the Tool-Calling agent                 #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired up with our tools.

    Args:
        model_name: Name of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the LLM provider (if required).
        api_base:   Optional custom base URL for the LLM provider.

    Returns:
        Configured :class:`ToolCallingAgent` instance.
    """

    tool_registry = [
        get_year_id_tool,
        get_category_id_tool,
        get_hedge_value_millions_tool,
        sum_numbers_tool,
        percentage_tool,
        list_categories_by_portfolio_group_tool,
        get_total_counterparty_exposure_tool,
        get_random_hedge_adjustment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tool_registry, model=model, return_full_result=True, max_steps=15)


###############################################################################
#                               CLI entry-point                              #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent with the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning and tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use with OpenAI.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if using OpenAI hosted service).")
    parser.add_argument("--api_base", default=None, help="Optional override for the OpenAI API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
