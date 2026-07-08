import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents* --------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent            # core agent class
    from smolagents.models import OpenAIModel          # wrapper for OpenAI-style chat models
    from smolagents.tools import tool                  # decorator to expose a function as a Tool
except ImportError as exc:  # pragma: no cover – raised during eval if package missing
    raise ImportError(
        "This script depends on the 'smolagents' package. Install it via\n"
        "   pip install smolagents\n" "before running the agent.") from exc

# ---------------------------------------------------------------------------
# Domain-specific logic comes from **tools_augmented.py**  -------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_period_id,
    get_valuation_movement,
    get_valuation_balance,
    list_movements_for_year,
    get_pension_plan_funding,
    get_average_funding,
)

##############################################################################
# Wrapper functions – convert raw Python callables into smolagents Tools      #
##############################################################################

@tool
def get_period_id_tool(year: int) -> int:  # noqa: D401
    """Return the internal *period_id* that corresponds to the supplied year.

    Args:
        year: Calendar year (for example **2014**).

    Returns:
        The integer *period_id* used by the accounting database for that year.
    """
    return get_period_id(year)


@tool
def get_valuation_movement_tool(period_id: int, movement_type: str) -> int:  # noqa: D401
    """Fetch a valuation-allowance movement amount.

    Args:
        period_id: The internal identifier previously obtained via
            ``get_period_id``.
        movement_type: Either ``"increase"`` or ``"decrease"``.

    Returns:
        Signed integer amount for the requested movement.
    """
    return get_valuation_movement(period_id, movement_type)


@tool
def get_valuation_balance_tool(period_id: int, balance_type: str) -> int:  # noqa: D401
    """Retrieve a year-end or start-of-year balance amount.

    Args:
        period_id: Internal identifier for the fiscal period.
        balance_type: ``"start_balance"`` or ``"end_balance"``.

    Returns:
        Integer balance amount corresponding to ``balance_type``.
    """
    return get_valuation_balance(period_id, balance_type)


@tool
def list_movements_for_year_tool(year: int) -> dict:  # noqa: D401
    """Return *all* valuation-allowance movements for a specific year.

    Args:
        year: Calendar year of interest (e.g. 2014).

    Returns:
        A mapping ``{movement_type: amount}`` such as ``{"increase": 2014,
        "decrease": -3176}``.
    """
    return list_movements_for_year(year)


# -------------------------- Distractor / auxiliary -------------------------

@tool
def get_pension_plan_funding_tool(year: int) -> float:  # noqa: D401
    """Fetch the company's pension-plan funding figure for *year*.

    Args:
        year: Calendar year of the desired funding datum.

    Returns:
        A floating-point value representing funding (USD millions).  *Not
        required* for solving the main task – provided as noise.
    """
    return get_pension_plan_funding(year)


@tool
def get_average_funding_tool(start_year: int, end_year: int) -> float:  # noqa: D401
    """Calculate average pension funding over a range of years (distractor).

    Args:
        start_year: First fiscal year in the range (inclusive).
        end_year:   Last fiscal year in the range (inclusive).

    Returns:
        The average funding level (float) across the specified years.
    """
    return get_average_funding(start_year, end_year)


##############################################################################
# Helper – build a ToolCallingAgent instance                                  #
##############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a smolagents *ToolCallingAgent*."""

    toolset: List = [
        get_period_id_tool,
        get_valuation_movement_tool,
        get_valuation_balance_tool,
        list_movements_for_year_tool,
        get_pension_plan_funding_tool,
        get_average_funding_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=8,          # ample for this task
        verbosity_level=20,   # include reasoning & tool calls in verbose output
        return_full_result=True,
    )
    return agent


##############################################################################
# CLI entry-point                                                            #
##############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key if needed")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": str(agent_result.messages),
        "steps": str(agent_result.steps) if hasattr(agent_result, "steps") else "",
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
