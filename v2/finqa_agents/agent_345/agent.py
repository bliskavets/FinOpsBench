import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependencies guaranteed to exist in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (they access the synthetic DB through
# tools_augmented.py that is part of this repo).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_accounts,
    list_account_ids_by_category,
    get_account_name,
    get_year_end_balance,
    sum_balances_for_account_ids,
    list_available_years,
    get_random_revenue_figure,
)

###############################################################################
#                              Tool wrappers                                  #
#                                                                              #
# The decorator ``@_make_tool`` turns an ordinary Python callable into a tool  #
# compatible with *smolagents*.  EVERY function therefore **must** have type   #
# annotations – most importantly a *return* type – otherwise smolagents will   #
# raise the exact error we just encountered.                                   #
###############################################################################


@_make_tool
def list_all_accounts_tool() -> List[Tuple[int, str, str]]:  # type: ignore[type-arg]
    """Return a list of *all* accounts in the finance database.

    Returns:
        List of tuples ``(account_id, name, category)``, sorted by ``account_id``.
    """

    return list_all_accounts()


@_make_tool
def list_account_ids_by_category_tool(category: str) -> List[int]:
    """Return the IDs of every account whose *category* matches the argument.

    Args:
        category: The account category to filter by (e.g. "interest_penalty_liability").

    Returns:
        List of integer ``account_id`` values.
    """

    return list_account_ids_by_category(category)


@_make_tool
def get_account_name_tool(account_id: int) -> str:  # noqa: D401 – simple wrapper
    """Return the human-readable *name* for ``account_id``.

    Args:
        account_id: Numeric identifier of the account.

    Returns:
        Descriptive account name.
    """

    return get_account_name(account_id)


@_make_tool
def get_year_end_balance_tool(account_id: int, year: int) -> float:
    """Return the 31-December balance (in millions USD) for ``account_id`` in ``year``.

    Args:
        account_id: Numeric identifier of the account.
        year: Calendar year (e.g. 2017).

    Returns:
        Year-end balance expressed in millions of USD.
    """

    return get_year_end_balance(account_id, year)


@_make_tool
def sum_balances_for_account_ids_tool(account_ids: List[int], year: int) -> float:
    """Return the **sum** of balances for ``account_ids`` in ``year``.

    Args:
        account_ids: List of account IDs to aggregate.
        year: Calendar year for which the balances should be summed.

    Returns:
        Total year-end balance (millions USD) across the supplied accounts.
    """

    return sum_balances_for_account_ids(account_ids, year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every calendar year that has *any* recorded balances.

    Returns:
        List of years in ascending order.
    """

    return list_available_years()


@_make_tool
def get_random_revenue_figure_tool(year: int) -> Optional[float]:
    """Return a single revenue figure (in millions) for ``year`` – mostly a red herring.

    Args:
        year: Calendar year.

    Returns:
        Revenue figure in millions, or ``None`` if not available.
    """

    return get_random_revenue_figure(year)

###############################################################################
#                      Helper to build a ToolCallingAgent                     #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a smolagents ``ToolCallingAgent`` wired to our wrappers."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_all_accounts_tool,
        list_account_ids_by_category_tool,
        get_account_name_tool,
        get_year_end_balance_tool,
        sum_balances_for_account_ids_tool,
        list_available_years_tool,
        get_random_revenue_figure_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,       # More than enough for the correct reasoning path
        verbosity_level=20, # Include tool-call logs in the verbose JSON output
        return_full_result=True,
    )

###############################################################################
#                                   main()                                    #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    """Run the LLM agent on a system prompt and persist the answer & reasoning."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAI-compatible API")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
