import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party – smolagents (the evaluation environment must provide it)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_security_categories,
    get_category_id,
    list_all_balance_sheet_dates,
    get_balance_sheet_date_id,
    get_security_cost_by_ids,
    get_security_market_value_by_ids,
    get_security_cost,
    get_security_market_value,
    # Distraction helpers
    get_fx_rate,
    portfolio_total_cost,
    compute_held_to_maturity_unrealised,
)

###############################################################################
# smolagents – expose every helper as a *tool*                                #
###############################################################################

@_tool
def list_all_security_categories_tool() -> List[str]:
    """Return every distinct investment-security *category* name in the database.

    Returns:
        List[str]: Sorted list with category names such as "available-for-sale".
    """
    return list_all_security_categories()


@_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable security *category_name* to its internal id.

    Args:
        category_name (str): Exact name of the category (e.g., "available-for-sale").

    Returns:
        int: The primary-key id associated with *category_name* in the database.
    """
    return get_category_id(category_name)


@_tool
def list_all_balance_sheet_dates_tool() -> List[str]:
    """Return every balance-sheet date stored in the database (ISO YYYY-MM-DD).

    Returns:
        List[str]: All distinct balance-sheet dates sorted chronologically.
    """
    return list_all_balance_sheet_dates()


@_tool
def get_balance_sheet_date_id_tool(bs_date: str) -> int:
    """Convert a balance-sheet date string into its internal id.

    Args:
        bs_date (str): Balance-sheet date in ISO format (e.g., "2005-03-31").

    Returns:
        int: Primary-key id corresponding to *bs_date* in the database.
    """
    return get_balance_sheet_date_id(bs_date)


@_tool
def get_security_cost_by_ids_tool(category_id: int, date_id: int) -> int:
    """Return the amortised *cost* for a given category/date key pair.

    Args:
        category_id (int): Primary-key id of the security category.
        date_id (int): Primary-key id of the balance-sheet date.

    Returns:
        int: Amortised cost in whole US dollars.
    """
    return get_security_cost_by_ids(category_id, date_id)


@_tool
def get_security_market_value_by_ids_tool(category_id: int, date_id: int) -> int:
    """Return the fair *market value* for a given category/date key pair.

    Args:
        category_id (int): Primary-key id of the security category.
        date_id (int): Primary-key id of the balance-sheet date.

    Returns:
        int: Market value in whole US dollars.
    """
    return get_security_market_value_by_ids(category_id, date_id)


# ---------------------------------------------------------------------------
# Convenience wrappers (one hop fewer)
# ---------------------------------------------------------------------------

@_tool
def get_security_cost_tool(category_name: str, bs_date: str) -> int:
    """Return amortised *cost* using human-readable identifiers.

    Args:
        category_name (str): Name of the security category.
        bs_date (str): Balance-sheet date in ISO format.

    Returns:
        int: Amortised cost (USD).
    """
    return get_security_cost(category_name, bs_date)


@_tool
def get_security_market_value_tool(category_name: str, bs_date: str) -> int:
    """Return fair *market value* using human-readable identifiers.

    Args:
        category_name (str): Name of the security category.
        bs_date (str): Balance-sheet date in ISO format.

    Returns:
        int: Market value (USD).
    """
    return get_security_market_value(category_name, bs_date)

# ---------------------------------------------------------------------------
# Distraction / *not* required for the optimal solution                       #
# ---------------------------------------------------------------------------

@_tool
def get_fx_rate_tool(currency: str, as_of: str) -> float:
    """Return the FX rate *currency* → USD for the given date (decoy).

    Args:
        currency (str): ISO currency code (e.g., "EUR").
        as_of (str): Date of the FX rate in ISO format (e.g., "2005-03-31").

    Returns:
        float: FX rate (units of currency per 1 USD).
    """
    return get_fx_rate(currency, as_of)


@_tool
def portfolio_total_cost_tool(category_name: str) -> int:
    """Return summed *cost* across *all* dates for the given category (decoy).

    Args:
        category_name (str): Name of the security category.

    Returns:
        int: Aggregate amortised cost (USD).
    """
    return portfolio_total_cost(category_name)


@_tool
def compute_held_to_maturity_unrealised_tool(bs_date: str) -> int:
    """Return unrealised gain/loss for held-to-maturity on *bs_date* (decoy).

    Args:
        bs_date (str): Balance-sheet date in ISO format.

    Returns:
        int: Cost minus market value for the held-to-maturity portfolio.
    """
    return compute_held_to_maturity_unrealised(bs_date)

###############################################################################
# Build smolagents ToolCallingAgent                                          #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all tools defined in this module.

    Args:
        model_name (str): HuggingFace / OpenAI chat-model id (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider (if required).
        api_base (Optional[str]): Base URL for the model provider (optional).

    Returns:
        ToolCallingAgent: Configured agent ready for `.run(system_prompt)`.
    """

    tool_objs = [
        list_all_security_categories_tool,
        get_category_id_tool,
        list_all_balance_sheet_dates_tool,
        get_balance_sheet_date_id_tool,
        get_security_cost_by_ids_tool,
        get_security_market_value_by_ids_tool,
        get_security_cost_tool,
        get_security_market_value_tool,
        # Distraction tools
        get_fx_rate_tool,
        portfolio_total_cost_tool,
        compute_held_to_maturity_unrealised_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=2,      # keep console output concise
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # pragma: no cover
    """Run the agent on a supplied system prompt and save outputs to files."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Model provider base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (plain answer & verbose trace)
    final_answer = agent_result.output.strip()
    Path(args.output).write_text(final_answer, encoding="utf-8")

    try:
        verbose_json = agent_result.json()
    except AttributeError:
        verbose_json = json.dumps(agent_result, default=str)
    Path(args.output_verbose).write_text(verbose_json, encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()