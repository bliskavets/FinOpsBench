import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.tools import tool as make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers  (all implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_location_id,
    get_cash_category_id,
    list_available_years,
    get_cash_amount_billion,
    compute_difference,
    get_exchange_rate,
    list_holidays,
)

###############################################################################
#   Tool wrappers                                                             #
###############################################################################

@make_tool
def get_location_id_tool(location_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a *location*.

    Args:
        location_name: Human-readable name of the location (e.g. "Foreign Subsidiaries").

    Returns:
        Integer ``location_id`` that uniquely identifies the location inside the database.
    """

    return get_location_id(location_name)


@make_tool
def get_cash_category_id_tool(category_name: str) -> int:  # noqa: D401
    """Return the internal identifier for a cash / investment *category*.

    Args:
        category_name: Category name such as "Cash, Cash Equivalents & Marketable Securities".

    Returns:
        Integer ``category_id`` that uniquely identifies the cash category in the database.
    """

    return get_cash_category_id(category_name)


@make_tool
def list_available_years_tool(location_id: int, category_id: int) -> List[int]:  # noqa: D401
    """List fiscal years that have data for a *(location, category)* pair.

    Args:
        location_id: Identifier obtained from ``get_location_id_tool``.
        category_id: Identifier obtained from ``get_cash_category_id_tool``.

    Returns:
        Ascending list of fiscal-year integers (e.g. ``[2010, 2011, 2012]``).
    """

    return list_available_years(location_id, category_id)


@make_tool
def get_cash_amount_billion_tool(
    fiscal_year: int, location_id: int, category_id: int
) -> float:  # noqa: D401
    """Retrieve the cash amount (in **billions USD**) for the specified keys.

    Args:
        fiscal_year: Fiscal year of interest (e.g. ``2012``).
        location_id: Location identifier as returned by ``get_location_id_tool``.
        category_id: Cash category identifier as returned by ``get_cash_category_id_tool``.

    Returns:
        Cash amount expressed in **billions of U.S. dollars**.
    """

    return get_cash_amount_billion(fiscal_year, location_id, category_id)


@make_tool
def compute_difference_tool(newer_amount: float, older_amount: float) -> float:  # noqa: D401
    """Compute the rounded difference ``newer_amount − older_amount``.

    Args:
        newer_amount: Monetary amount (billions USD) for the more recent period.
        older_amount: Monetary amount (billions USD) for the earlier period.

    Returns:
        Difference **in billions USD**, rounded to one decimal place. A positive
        value indicates an *increase* while a negative value indicates a *decrease*.
    """

    return compute_difference(newer_amount, older_amount)

###############################################################################
#  Decoy / supplementary tools – not required for the optimal solution       #
###############################################################################

@make_tool
def get_exchange_rate_tool(date: str, currency: str) -> float:  # noqa: D401
    """Return the USD→currency exchange rate for a given date (decoy).

    Args:
        date: ISO date string ``YYYY-MM-DD``.
        currency: Target currency code – either ``"EUR"`` or ``"GBP"``.

    Returns:
        Floating-point exchange rate.
    """

    return get_exchange_rate(date, currency)


@make_tool
def list_holidays_tool(country: str, year: int) -> List[str]:  # noqa: D401
    """List public holidays for *country* in *year* (decoy).

    Args:
        country: ISO country code (e.g. ``"US"``).
        year:   Four-digit calendar year.

    Returns:
        List of holiday names occurring in that year for the country.
    """

    return list_holidays(country, year)

###############################################################################
#  Build the ToolCallingAgent                                                #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Create a *smolagents* ``ToolCallingAgent`` wired to the above tools."""

    tool_objs = [
        get_location_id_tool,
        get_cash_category_id_tool,
        list_available_years_tool,
        get_cash_amount_billion_tool,
        compute_difference_tool,
        get_exchange_rate_tool,  # decoy
        list_holidays_tool,      # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,  # high verbosity for debugging
        return_full_result=True,
    )

###############################################################################
#  CLI entry-point                                                           #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent, capture answer & reasoning trace from standard CLI args."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="File for the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning steps and tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist succinct final answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose artefacts for debugging
    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
