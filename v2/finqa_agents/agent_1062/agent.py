import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    fetch_balance_sheet_line_item,
    compute_total_debt,
    compute_liquid_assets,
    calculate_ratio,
)

# ---------------------------------------------------------------------------
#   🔧  WRAP HELPERS AS TOOL FUNCTIONS  🔧
# ---------------------------------------------------------------------------
# smolagents validates the signature against the tool's docstring.  Therefore
# each parameter **must** be documented under an "Args:" section.
# ---------------------------------------------------------------------------


@tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the database."""

    return list_companies()


@tool
def fetch_balance_sheet_line_item_tool(company: str, year: int, metric_key: str) -> float:
    """Look up a single balance-sheet figure (in millions of USD).

    Args:
        company: Exact company name (e.g., "3M").
        year: Fiscal year (e.g., 2007).
        metric_key: Balance-sheet metric key such as ``short_term_debt``,
            ``long_term_debt``, ``cash_equivalents`` or
            ``marketable_securities``.

    Returns:
        Requested numeric value expressed in millions of USD.
    """

    return fetch_balance_sheet_line_item(company, year, metric_key)


@tool
def compute_total_debt_tool(short_term_debt: float, long_term_debt: float) -> float:
    """Sum short-term and long-term debt to obtain TOTAL debt.

    Args:
        short_term_debt: Short-term debt (millions USD).
        long_term_debt: Long-term debt (millions USD).

    Returns:
        Total debt (short-term + long-term) in millions USD.
    """

    return compute_total_debt(short_term_debt, long_term_debt)


@tool
def compute_liquid_assets_tool(cash_equivalents: float, marketable_securities: float) -> float:
    """Sum cash equivalents and marketable securities to obtain liquid assets.

    Args:
        cash_equivalents: Cash & cash equivalents (millions USD).
        marketable_securities: Marketable securities (millions USD).

    Returns:
        Total liquid assets in millions USD.
    """

    return compute_liquid_assets(cash_equivalents, marketable_securities)


@tool
def calculate_ratio_tool(numerator: float, denominator: float, decimal_places: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *decimal_places* digits.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.
        decimal_places: Number of decimal places to round to (default = 2).

    Returns:
        Rounded ratio as a float.
    """

    return calculate_ratio(numerator, denominator, decimal_places)


TOOLS = [
    list_companies_tool,
    fetch_balance_sheet_line_item_tool,
    compute_total_debt_tool,
    compute_liquid_assets_tool,
    calculate_ratio_tool,
]

# ---------------------------------------------------------------------------
# Helper that constructs the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the financial-analysis tools.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the provider (if required).
        api_base: Alternate base URL for the API (optional).

    Returns:
        A configured ToolCallingAgent instance ready to run.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# 🏃‍♂️  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to store the full agent trace (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(str(result.output).strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
