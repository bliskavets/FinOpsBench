import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Ensure the augmented SQLite DB exists -------------------------------------
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented as _db_gen
from pathlib import Path as _Path
_DB_PATH = _Path(__file__).parent / "synthetic_finance.db"
if not _DB_PATH.exists():
    _db_gen.create_augmented_db(_DB_PATH)

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions (imported from our tool layer) ------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_account_id,
    get_year_end_balance,
    compute_abs_difference,
    list_balances_for_account,
    describe_account,
    get_random_period_balance,
)

# ---------------------------------------------------------------------------
# Wrap each callable with @tool so the LLM can invoke them -------------------
# ---------------------------------------------------------------------------


@tool
def resolve_account_id_tool(account_name_or_alias: str) -> int:
    """Resolve an account identifier.

    Args:
        account_name_or_alias: The full account name (e.g. "Allowance for Uncollectible Accounts")
            or a common alias such as "Bad Debt Reserve".

    Returns:
        The canonical integer ``account_id`` used internally by the database.
    """
    return resolve_account_id(account_name_or_alias)


@tool
def get_year_end_balance_tool(account_id: int, fiscal_year: int) -> float:
    """Fetch the December-31 balance for a given account and year.

    Args:
        account_id: Canonical account id obtained from ``resolve_account_id_tool``.
        fiscal_year: Four-digit year for which the balance is requested (e.g. 2018).

    Returns:
        The year-end balance (signed float) for the specified account.
    """
    return get_year_end_balance(account_id, fiscal_year)


@tool
def compute_abs_difference_tool(value1: float, value2: float) -> float:
    """Compute the absolute difference between two numeric values.

    Args:
        value1: First numeric value.
        value2: Second numeric value.

    Returns:
        ``abs(value1 - value2)``.
    """
    return compute_abs_difference(value1, value2)


@tool
def list_balances_for_account_tool(
    account_id: int,
    start_year: int,
    end_year: int,
    include_interim: bool = False,
) -> List[tuple]:
    """List balances for an account over multiple years.

    Args:
        account_id: Canonical account id.
        start_year: First fiscal year in range (inclusive).
        end_year: Last fiscal year in range (inclusive).
        include_interim: If ``True`` also return interim-period balances; otherwise
            only December-31 figures are returned.

    Returns:
        A list of tuples ``(year, period_code, balance)`` ordered by year.
    """
    return list_balances_for_account(account_id, start_year, end_year, include_interim)


@tool
def describe_account_tool(account_name_or_alias: str) -> str:
    """Return a plain-English description of the specified account.

    Args:
        account_name_or_alias: Account name or alias.

    Returns:
        A short explanatory sentence about the account.
    """
    return describe_account(account_name_or_alias)


@tool
def get_random_period_balance_tool(account_name_or_alias: str, fiscal_year: int) -> float:
    """Retrieve a random fiscal-period balance for exploratory purposes.

    Args:
        account_name_or_alias: Account name or alias.
        fiscal_year: Year for which a random period balance is requested.

    Returns:
        A randomly selected balance (float) for the given year.  Use with caution.
    """
    return get_random_period_balance(account_name_or_alias, fiscal_year)


# All wrapped tools we expose to the agent
_TOOLS = [
    resolve_account_id_tool,
    get_year_end_balance_tool,
    compute_abs_difference_tool,
    list_balances_for_account_tool,
    describe_account_tool,
    get_random_period_balance_tool,
]

# ---------------------------------------------------------------------------
# Helper – build ToolCallingAgent instance ----------------------------------
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a smolagents ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key: API key for the LLM provider.
        api_base: Optional custom base URL for the API.

    Returns:
        An initialised ``ToolCallingAgent`` ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_TOOLS,
        model=model,
        max_steps=10,
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# JSON-serialisation helper --------------------------------------------------
# ---------------------------------------------------------------------------

def _serialise_message(msg) -> dict:
    """Convert an internal chat message to a JSON-serialisable mapping."""
    role = getattr(msg, "role", None)
    content = getattr(msg, "content", None)
    return {"role": role, "content": content} if role and content else {"message": str(msg)}


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent and persist both the answer and the verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File for the agent's final answer (plain text).")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool history.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [_serialise_message(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()