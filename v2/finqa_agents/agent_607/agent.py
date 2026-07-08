import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – expected to be available in the evaluation env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "The `smolagents` package must be installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helpers (actual business logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    convert_natural_date_to_iso,
    find_company_id,
    get_normalised_value,
    compute_total_profit,
    # distraction helpers – keep them exposed so the agent has to pick wisely
    list_sector_companies,
    get_close_price,
)

###############################################################################
# 1️⃣  Wrap *each* helper in a smolagents-compatible Tool with RICH docstrings
###############################################################################


@_make_tool
def convert_natural_date_to_iso_tool(date_str: str) -> str:
    """Convert a natural-language date to ISO format.

    Args:
        date_str: Human-readable date such as "may 31 2012" or
            "December 31 2017" (case-insensitive, extra whitespace allowed).

    Returns:
        The same date expressed as an ISO formatted string "YYYY-MM-DD".
    """
    return convert_natural_date_to_iso(date_str)


@_make_tool
def find_company_id_tool(company_name: str) -> int:
    """Look up the internal numeric identifier for a company.

    Args:
        company_name: Exact company name, e.g. "Global Payments".

    Returns:
        The *integer* ID assigned to that company inside the database.

    Raises:
        ValueError: If the company cannot be found.
    """
    cid = find_company_id(company_name)
    if cid is None:
        raise ValueError(f"Company '{company_name}' not found in DB")
    return cid


@_make_tool
def get_normalised_value_tool(company_id: int, iso_date: str) -> float:
    """Retrieve the $100-normalised cumulative value for a company/date.

    Args:
        company_id: Database identifier obtained via *find_company_id_tool*.
        iso_date: Reference date in ISO format (YYYY-MM-DD).

    Returns:
        The cumulative value (float) if available.

    Raises:
        ValueError: If the record does not exist.
    """
    val = get_normalised_value(company_id, iso_date)
    if val is None:
        raise ValueError("Cumulative value not found for supplied inputs")
    return val


@_make_tool
def compute_total_profit_tool(
    initial_investment: float, start_cum_value: float, end_cum_value: float
) -> int:
    """Calculate the absolute dollar profit of an investment.

    Args:
        initial_investment: Principal amount in dollars (e.g., 1_000_000).
        start_cum_value: $100-normalised cumulative value at the *start* date.
        end_cum_value:   $100-normalised cumulative value at the *end* date.

    Returns:
        Profit rounded to the nearest whole dollar (int).
    """
    return compute_total_profit(initial_investment, start_cum_value, end_cum_value)

###############################################################################
# Distraction / supplementary tools – *not required* for the optimal chain
###############################################################################


@_make_tool
def list_sector_companies_tool(sector_name: str) -> List[str]:
    """List companies that belong to a specified sector. (Decoy tool)

    Args:
        sector_name: Sector label, e.g. "Information Technology".

    Returns:
        A list of company names within that sector.
    """
    return list_sector_companies(sector_name)


@_make_tool
def get_close_price_tool(company_name: str, iso_date: str) -> float:
    """Fetch the daily closing share price for a company/date. (Decoy tool)

    Args:
        company_name: Company name.
        iso_date: ISO date string.

    Returns:
        Closing price as a float.

    Raises:
        ValueError: If the price is not found.
    """
    price = get_close_price(company_name, iso_date)
    if price is None:
        raise ValueError("Close price unavailable for given inputs")
    return price

###############################################################################
# 2️⃣  Helper to build a ToolCallingAgent wired with our toolset
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Return a *ToolCallingAgent* instance configured with our tools.

    Args:
        model_name: Model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the chosen model provider.
        api_base:   Optional custom base URL.

    Returns:
        Instantiated *ToolCallingAgent* ready for `.run()`.
    """

    tool_suite = [
        convert_natural_date_to_iso_tool,
        find_company_id_tool,
        get_normalised_value_tool,
        compute_total_profit_tool,
        # Distractions:
        list_sector_companies_tool,
        get_close_price_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_suite,
        model=llm,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point – obeys the required interface contract
###############################################################################


def main() -> None:
    """Run the LLM agent, persist its short answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1. Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2. Build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3. Persist outputs
    Path(args.output).write_text(final_answer)

    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "output": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
