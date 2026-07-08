import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_years,
    get_net_sales_billion,
    list_monthly_interest_income,
    get_annual_interest_income,
    list_income_statement_items,
    get_effective_tax_rate,
)

###############################################################################
# Wrap every helper in a *smolagents* Tool ‑ proper docstrings are mandatory  #
###############################################################################

@_make_tool
def list_financial_years_tool() -> List[int]:
    """Return all fiscal years that have any financial data stored."""
    return list_financial_years()


@_make_tool
def get_net_sales_billion_tool(year: int) -> float:
    """Return the company’s net-sales figure for *year*.

    Args:
        year: Fiscal year for which to fetch the net-sales amount (e.g. ``2010``).

    Returns:
        Net-sales amount expressed in **billions** of US dollars.
    """
    return get_net_sales_billion(year)


@_make_tool
def list_monthly_interest_income_tool(year: int) -> List[float]:
    """Return the 12 monthly interest-income values for *year*.

    Args:
        year: Fiscal year whose monthly interest-income figures are requested.

    Returns:
        A list of 12 floats (millions of USD) ordered January → December.
    """
    return list_monthly_interest_income(year)


@_make_tool
def get_annual_interest_income_tool(year: int) -> float:
    """Return the *annual* interest-income amount for *year*.

    Args:
        year: Fiscal year for which to compute the annual interest income.

    Returns:
        Interest-income figure (millions of USD) obtained by summing the 12
        monthly amounts stored in the database.
    """
    return get_annual_interest_income(year)


@_make_tool
def list_income_statement_items_tool(year: int) -> List[Tuple[str, float]]:
    """Return miscellaneous income-statement items for *year*.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of ``(item_name, amount_million)`` tuples.  Many of the returned
        items are *not* needed for the target calculation—they are included to
        mimic realistic data noise.
    """
    return list_income_statement_items(year)


@_make_tool
def get_effective_tax_rate_tool(year: int) -> float:
    """Return the company’s effective income-tax rate for *year*.

    Args:
        year: Fiscal year whose effective tax rate is requested.

    Returns:
        Effective tax rate expressed as a percentage (e.g. ``24.0`` for 24 %).
    """
    return get_effective_tax_rate(year)


###############################################################################
# Utility – build the ToolCallingAgent wired to the above tool objects        #
###############################################################################

def build_agent(*,
                model_name: str = "gpt-3.5-turbo-0613",
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    tool_objects = [
        list_financial_years_tool,
        get_net_sales_billion_tool,
        list_monthly_interest_income_tool,
        get_annual_interest_income_tool,
        list_income_statement_items_tool,
        get_effective_tax_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent’s reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt.
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate the agent and run it.
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # `run_result` is a smolagents ChatResult; `.output` holds the final answer.
    answer_str: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs.
    Path(args.output).write_text(answer_str)

    verbose_payload = {
        "answer": answer_str,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # graceful fallback
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
