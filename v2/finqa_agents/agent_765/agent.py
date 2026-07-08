import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

# ---------------------------------------------------------------------------
# Optional dependency: make the file work even when *smolagents* is absent   
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _mk_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Import the domain-specific logic that actually queries the database          
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_fuel_stats,
    get_fuel_expense_millions,
    get_fuel_share_percentage,
    compute_total_operating_expenses,
    # The following are purely distractors – still exposed to the agent
    get_average_crude_oil_price,
    list_operating_expense_components,
    get_total_revenue,
)

###############################################################################
# 1️⃣  Wrap helper functions as *smolagents* tools (only if available)        #
###############################################################################
TOOL_LIST: List[Any] = []  # populated only when smolagents is importable
if SMOLAGENTS_AVAILABLE:

    @_mk_tool
    def list_years_with_fuel_stats_tool() -> List[int]:
        """Return a sorted list of fiscal years that have flight-fuel data."""
        return list_years_with_fuel_stats()

    @_mk_tool
    def get_fuel_expense_millions_tool(year: int) -> float:
        """Aircraft fuel expense for a specific fiscal year.

        Args:
            year: The fiscal year whose aircraft fuel expense (USD millions)
                should be returned.  Example: 2017.
        Returns:
            Fuel expense in USD millions for the given *year*.
        """
        return get_fuel_expense_millions(year)

    @_mk_tool
    def get_fuel_share_percentage_tool(year: int) -> float:
        """Fuel cost as a share of total operating expenses.

        Args:
            year: Fiscal year for which to retrieve the fuel-expense share
                (percentage of total operating expenses).
        Returns:
            Percentage value such as ``19.6`` meaning 19.6 %.
        """
        return get_fuel_share_percentage(year)

    @_mk_tool
    def compute_total_operating_expenses_tool(
        fuel_expense_mil: float, fuel_share_pct: float
    ) -> float:
        """Compute total operating expenses from fuel figures.

        Args:
            fuel_expense_mil: Aircraft fuel expense expressed in USD millions.
            fuel_share_pct:  Share of total operating expenses that the fuel
                expense represents (percentage, e.g. 19.6).
        Returns:
            Total operating expenses in USD millions derived via the formula::

                total_opex = fuel_expense_mil / (fuel_share_pct / 100)
        """
        return compute_total_operating_expenses(fuel_expense_mil, fuel_share_pct)

    # ------------------------------  Distractors  ---------------------------
    @_mk_tool
    def get_average_crude_oil_price_tool(year: int) -> float:
        """Average crude-oil price (USD/bbl) – contextual, not required.

        Args:
            year: Fiscal year.
        Returns:
            Average spot price for crude oil (USD per barrel).
        """
        return get_average_crude_oil_price(year)

    @_mk_tool
    def list_operating_expense_components_tool(year: int) -> List[Tuple[str, float]]:
        """Breakdown of operating expenses for a fiscal year.

        Args:
            year: Fiscal year whose expense components should be returned.
        Returns:
            List of tuples ``(component_name, expense_mil)``.
        """
        return list_operating_expense_components(year)

    @_mk_tool
    def get_total_revenue_tool(year: int) -> float:
        """Company revenue for a fiscal year – distraction.

        Args:
            year: Fiscal year.
        Returns:
            Total revenue (USD millions).
        """
        return get_total_revenue(year)

    TOOL_LIST = [
        list_years_with_fuel_stats_tool,
        get_fuel_expense_millions_tool,
        get_fuel_share_percentage_tool,
        compute_total_operating_expenses_tool,
        get_average_crude_oil_price_tool,       # noise
        list_operating_expense_components_tool, # noise
        get_total_revenue_tool,                 # noise
    ]

###############################################################################
# 2️⃣  Deterministic fallback path (no LLM / offline execution)               #
###############################################################################

def _deterministic_solution() -> str:
    """Return the correct answer by directly invoking helper functions."""
    if 2017 not in list_years_with_fuel_stats():
        raise RuntimeError("Year 2017 not found in database – environment corrupted.")

    fuel_expense = get_fuel_expense_millions(2017)
    fuel_share = get_fuel_share_percentage(2017)
    total_opex = compute_total_operating_expenses(fuel_expense, fuel_share)
    return f"{int(round(total_opex))}\n"

###############################################################################
# 3️⃣  LLM execution path (only if smolagents + API key are available)        #
###############################################################################

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> str:
    """Execute the task through a *smolagents* ToolCallingAgent when possible."""

    # Fallback to deterministic if smolagents missing or no creds supplied
    if not (SMOLAGENTS_AVAILABLE and api_key):
        return _deterministic_solution()

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=TOOL_LIST, model=model, max_steps=10, verbosity_level=0)
    result = agent.run(system_prompt)

    # Handle both result object shapes that smolagents may return
    answer_txt = result.output if hasattr(result, "output") else str(result)  # type: ignore[attr-defined]
    return answer_txt.strip() + "\n"

###############################################################################
# 4️⃣  Command-line interface                                                 #
###############################################################################

def main() -> None:
    """Parse CLI arguments, execute agent (or fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the airline fuel-cost QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()
    final_answer = _run_llm_agent(
        system_prompt=system_prompt,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # ------------------------------  Persist  ------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer.strip(),
        "used_smolagents": SMOLAGENTS_AVAILABLE and bool(args.api_key),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
