import argparse
import json
from pathlib import Path

from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# External deps
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
except ImportError:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    )

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_standard_sensitivity_libor_shift,
    get_annual_interest_expense_impact,
    convert_millions_to_ten_thousand_units,
    list_libor_shift_narratives,
    list_fx_currencies,
    get_fx_forward_contracts_for_currency,
)

from smolagents.tools import tool as _make_tool


@_make_tool
def get_standard_sensitivity_libor_shift_tool() -> int:
    """Return the LIBOR shift (in basis points) that the company routinely uses
    for interest-expense *sensitivity* disclosures in its SEC filings.

    Historically, the company reports the impact of a ±100-basis-point move,
    so this tool returns **100**.

    Args:
    Returns:
        LIBOR shift (in basis points) that the company routinely uses
        for interest-expense *sensitivity* disclosures in its SEC filings.
    """
    return get_standard_sensitivity_libor_shift()


@_make_tool
def get_annual_interest_expense_impact_tool(year: int, shift_bp: int) -> float:
    """Return how much the company's *annual* interest expense would change
    (in millions of USD) **for the given fiscal *year*** if 3-month LIBOR were
    to move by *shift_bp* basis points.

    Args:
        year: Fiscal year (e.g., 2009).
        shift_bp: Magnitude of the LIBOR move in basis points (e.g., 100).
    Returns:
        Change in interest expense (USD, *millions*).
    """
    return get_annual_interest_expense_impact(year, shift_bp)


@_make_tool
def convert_millions_to_ten_thousand_units_tool(amount_millions: float) -> int:
    """Convert an amount expressed in *millions* of dollars to the dataset's
    unit of measurement, namely **tens of thousands of dollars**.

    Args:
        amount_millions: Amount in millions of dollars (e.g., 2.5).
    Returns:
        Amount in tens of thousands of dollars (e.g., 250).
    """
    return convert_millions_to_ten_thousand_units(amount_millions)

###############################################################################
# Supplementary / distraction tools – **not required** for the optimal plan
###############################################################################

@_make_tool
def list_libor_shift_narratives_tool() -> Dict[int, str]:
    """Return a mapping from `shift_bp` values to their human-readable narrative.

    Provided to tempt agents into extra (unnecessary) steps.

    Args:
    Returns:
        A mapping from `shift_bp` values to their human-readable narrative.
    """
    return list_libor_shift_narratives()


@_make_tool
def list_fx_currencies_tool() -> List[str]:
    """Return the ISO currency codes present in *fx_currencies* table.

    Completely irrelevant to the interest-expense task but adds noise.

    Args:
    Returns:
        A list of ISO currency codes present in *fx_currencies* table.
    """
    return list_fx_currencies()


@_make_tool
def get_fx_forward_contracts_for_currency_tool(currency_code: str) -> List[dict]:
    """Return a list of forward FX contracts for the specified currency.

    Each contract is represented as a dict with keys:
    ``contract_id, notional_usd, settlement_date, fair_value_usd``.

    This tool is a decoy; it is *not* needed for the final answer.

    Args:
        currency_code: ISO currency code (e.g., 'USD').
    Returns:
        A list of forward FX contracts for the specified currency.
    """
    return get_fx_forward_contracts_for_currency(currency_code)


def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objs = [
        get_standard_sensitivity_libor_shift_tool,
        get_annual_interest_expense_impact_tool,
        convert_millions_to_ten_thousand_units_tool,
        list_libor_shift_narratives_tool,
        list_fx_currencies_tool,
        get_fx_forward_contracts_for_currency_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument(
        "--model_name",
        default="gpt-3.5-turbo-0613",
        help="OpenAI chat-model name passed through to smolagents",
    )
    parser.add_argument(
        "--api_key",
        default=None,
        help="OpenAI API key",
    )
    parser.add_argument(
        "--api_base",
        default=None,
        help="OpenAI base URL",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    embedded_answer = agent.run(system_prompt)
    final_answer = embedded_answer.output
    embedded_answer = json.dumps({'output': embedded_answer.output, 'messages': str(embedded_answer.messages)})

    # ---------------------------------------------------------------------
    # 3️⃣  Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(embedded_answer))


if __name__ == "__main__":
    main()