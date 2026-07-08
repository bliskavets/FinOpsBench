import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party imports (available in the evaluation runtime)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The evaluation environment must have the 'smolagents' package. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_reserve_categories_for_year,
    get_reserve_amount,
    percentage,
    # ─── Distraction helpers – exposed but **not** needed for the solution ───
    get_total_production_for_year,
    get_average_commodity_price,
    get_royalty_bracket_for_price,
)

###############################################################################
# Wrapper helpers – every callable made available to the LLM **must** have a
# Google-style docstring so that *smolagents* can derive a valid JSON schema.
###############################################################################

@_tool
def list_available_fiscal_years_tool() -> List[int]:
    """List all fiscal years that have reserve data.

    Returns:
        List[int]: Ordered list of years, e.g. ``[2006, 2007, 2008, 2009]``.
    """
    return list_available_fiscal_years()


@_tool
def get_reserve_categories_for_year_tool(year: int) -> List[str]:
    """Return reserve-change categories available for a given year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2008``).

    Returns:
        List[str]: Category codes such as ``["beginning_of_year", "production"]``.
    """
    return get_reserve_categories_for_year(year)


@_tool
def get_reserve_amount_tool(year: int, category_code: str) -> float:
    """Fetch the amount (million barrels) for a year & reserve category.

    Args:
        year (int): Fiscal year (e.g., ``2008``).
        category_code (str): Reserve-change category code (e.g., ``"end_of_year"``).

    Returns:
        float: Stored amount expressed in millions of barrels (can be negative).
    """
    return get_reserve_amount(year, category_code)


@_tool
def percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator* as a percentage.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value. **Must not** be zero.
        decimals (int, optional): Number of decimal places. Defaults to ``1``.

    Returns:
        str: Formatted percentage string, e.g. ``"1.5%"``.
    """
    return percentage(numerator, denominator, decimals)

###############################################################################
# Distractor / optional tools – included to enlarge the search space
###############################################################################

@_tool
def get_total_production_for_year_tool(year: int) -> float:
    """Return the production figure (negative) for a fiscal year.

    Args:
        year (int): Fiscal year (e.g., ``2008``).

    Returns:
        float: Production amount in millions of barrels (negative by convention).
    """
    return get_total_production_for_year(year)


@_tool
def get_average_commodity_price_tool(commodity: str, start_date: str, end_date: str) -> float:
    """Average USD price for a commodity over a date range (decoy helper).

    Args:
        commodity (str): Commodity code, e.g. ``"WTI"``.
        start_date (str): ISO-8601 start date.
        end_date (str): ISO-8601 end date.

    Returns:
        float: Arithmetic average price in USD per barrel.
    """
    return get_average_commodity_price(commodity, start_date, end_date)


@_tool
def get_royalty_bracket_for_price_tool(oil_price_usd: float) -> Tuple[float, float]:
    """Return (min_rate, max_rate) royalty bracket for a given oil price.

    Args:
        oil_price_usd (float): Hypothetical WTI price in USD per barrel.

    Returns:
        Tuple[float, float]: Corresponding ``(min_rate, max_rate)`` values.
    """
    return get_royalty_bracket_for_price(oil_price_usd)

# ---------------------------------------------------------------------------
# Build ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to all helper tools.

    Args:
        model_name (str): Model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom API base.

    Returns:
        ToolCallingAgent: Configured agent instance ready for interaction.
    """
    tool_objects = [
        list_available_fiscal_years_tool,
        get_reserve_categories_for_year_tool,
        get_reserve_amount_tool,
        percentage_tool,
        # ─── Distractions below ───
        get_total_production_for_year_tool,
        get_average_commodity_price_tool,
        get_royalty_bracket_for_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Optional alternate OpenAI API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="File where verbose reasoning JSON will be stored")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
