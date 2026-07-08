import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_account_names as _get_account_names,
    get_account_id as _get_account_id,
    get_balance_usd_mn as _get_balance_usd_mn,
    get_category_id as _get_category_id,
    list_income_categories as _list_income_categories,
    get_income_amount as _get_income_amount,
    compute_simple_return as _compute_simple_return,
    format_percentage as _format_percentage,
    get_total_interest_income as _get_total_interest_income,
    get_random_account_balance as _get_random_account_balance,
)

# ---------------------------------------------------------------------------
# Tool wrapper helpers – docstrings MUST use Google-style so smolagents can
# automatically derive JSON schemas.
# ---------------------------------------------------------------------------


@_make_tool
def get_account_names() -> List[str]:
    """Return every account name stored in the finance database.

    Returns:
        list[str]: A list containing the human-readable names of all accounts.
    """
    return _get_account_names()


@_make_tool
def get_account_id(account_name: str) -> Optional[int]:
    """Resolve an account name to its numeric identifier.

    Args:
        account_name (str): Exact account name (e.g. "Investment Portfolio").

    Returns:
        Optional[int]: The *account_id* if the name exists, otherwise ``None``.
    """
    return _get_account_id(account_name)


@_make_tool
def get_balance_usd_mn(account_id: int, year: int) -> Optional[float]:
    """Fetch the year-end balance for a given account and fiscal year.

    Args:
        account_id (int): Numeric identifier of the account.
        year (int): Fiscal year of interest, e.g. 2013.

    Returns:
        Optional[float]: Balance in **millions** of USD or ``None`` if absent.
    """
    return _get_balance_usd_mn(account_id, year)


@_make_tool
def get_category_id(category_name: str) -> Optional[int]:
    """Resolve an income-category name to its numeric identifier.

    Args:
        category_name (str): Category label (e.g. "InterestIncome").

    Returns:
        Optional[int]: The *category_id* or ``None`` if not found.
    """
    return _get_category_id(category_name)


@_make_tool
def list_income_categories() -> List[str]:
    """List every income-category name present in the database.

    Returns:
        list[str]: All category names (mostly distracting).
    """
    return _list_income_categories()


@_make_tool
def get_income_amount(account_id: int, category_id: int, year: int) -> Optional[float]:
    """Retrieve the income amount for the specified triple.

    Args:
        account_id (int): Numeric identifier of the account.
        category_id (int): Numeric identifier of the income category.
        year (int): Fiscal year (e.g. 2013).

    Returns:
        Optional[float]: Income in millions of USD or ``None`` if absent.
    """
    return _get_income_amount(account_id, category_id, year)


@_make_tool
def compute_simple_return(numerator: float, denominator: float, as_percentage: bool = False) -> float:
    """Compute a simple rate of return.

    Args:
        numerator (float): Amount earned (e.g. interest income).
        denominator (float): Amount invested (e.g. cash balance).
        as_percentage (bool, optional): If ``True`` multiply the result by 100.

    Returns:
        float: Return in decimal or percent form depending on *as_percentage*.
    """
    return _compute_simple_return(numerator, denominator, as_percentage=as_percentage)


@_make_tool
def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value (float): Numeric percentage (e.g. 1.5 for 1.5%).
        decimals (int, optional): Number of decimal places to include.

    Returns:
        str: Formatted percentage, e.g. "1.5%".
    """
    return _format_percentage(value, decimals)


# ---------------------------- Distractor tools ----------------------------


@_make_tool
def get_total_interest_income(year: int) -> float:
    """Company-wide aggregate of the *InterestIncome* category.

    Args:
        year (int): Fiscal year to aggregate.

    Returns:
        float: Total interest income across **all** accounts (millions USD).
    """
    return _get_total_interest_income(year)


@_make_tool
def get_random_account_balance(year: int) -> Tuple[str, float]:
    """Return a random account together with its balance (decoy).

    Args:
        year (int): Fiscal year to sample.

    Returns:
        tuple[str, float]: Pair ``(account_name, balance_mn)``.
    """
    return _get_random_account_balance(year)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------


def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): Chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom base URL, if any.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tool_objects = [
        get_account_names,
        get_account_id,
        get_balance_usd_mn,
        get_category_id,
        list_income_categories,
        get_income_amount,
        compute_simple_return,
        format_percentage,
        get_total_interest_income,
        get_random_account_balance,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning & tool-call trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file (txt)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
