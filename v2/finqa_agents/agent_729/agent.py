import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool  # decorator that exposes a fn as a JSON-callable tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation infra must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific back-end implementations (already written in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  – import after smolagents check
    list_accounts,
    get_account_id,
    get_journal_entries,
    get_allowance_end_balance,
    compute_percentage_change,
    get_random_noise_account,
)

###############################################################################
# Tool wrappers – every function must contain **Google-style** docstrings so  #
# that `smolagents` can auto-derive JSON schemas for function calling.         #
###############################################################################

@_tool
def list_accounts_tool() -> List[tuple]:
    """Return the list of ledger accounts.

    Returns:
        List[Tuple[str, str]]: Each tuple contains ``(account_code, account_name)``.
    """

    return list_accounts()


@_tool
def get_account_id_tool(account_code: str) -> int:
    """Translate an account code to its internal numeric identifier.

    Args:
        account_code (str): The ledger account code (e.g., "AR-ALW").

    Returns:
        int: The numeric ``account_id`` used internally by the database.
    """

    return get_account_id(account_code)


@_tool
def get_journal_entries_tool(
    account_code: str,
    entry_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
) -> List[Dict]:
    """Fetch journal entries for a specified account with optional filters.

    Args:
        account_code (str): Ledger account code to query.
        entry_type (str, optional): Filter by entry type ("BEGIN", "INCREASE", "RECOVERY", "END").
        fiscal_year (int, optional): Restrict results to a single fiscal year (e.g., 2010).

    Returns:
        List[Dict]: A list where each dict has keys ``fiscal_year``, ``entry_type`` and ``amount_usd_k``.
    """

    return get_journal_entries(account_code, entry_type=entry_type, fiscal_year=fiscal_year)


@_tool
def get_allowance_end_balance_tool(account_code: str, year: int) -> int:
    """Return the year-end ("END") balance for a given account.

    Args:
        account_code (str): Ledger account code (e.g., "AR-ALW").
        year (int): Fiscal year of interest (e.g., 2010).

    Returns:
        int: Ending balance in **thousands of USD**.
    """

    return get_allowance_end_balance(account_code, year)


@_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent numeric value.
        old_value (float): The baseline numeric value.

    Returns:
        float: ``(new_value - old_value) / old_value * 100``. Negative => decrease.
    """

    return compute_percentage_change(new_value, old_value)


@_tool
def get_random_noise_account_tool() -> tuple:
    """Return a random (likely irrelevant) allowance account.

    Returns:
        Tuple[str, str]: ``(account_code, account_name)`` for a non-AR allowance account.
    """

    return get_random_noise_account()


###############################################################################
# Construct the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to the defined tools.

    Args:
        model_name (str): Chat model identifier (OpenAI compatible).
        api_key (str, optional): OpenAI API key (falls back to env var).
        api_base (str, optional): Alternate base URL for the OpenAI API.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    tools = [
        list_accounts_tool,
        get_account_id_tool,
        get_journal_entries_tool,
        get_allowance_end_balance_tool,
        compute_percentage_change_tool,
        get_random_noise_account_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI – orchestrates a single run and persists outputs
###############################################################################

def main() -> None:  # noqa: D401 – imperative entry-point
    """Run the LLM agent with the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Run the allowance-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var also respected)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for proxies / Azure)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)

    # Ensure JSON-serialisable trace
    trace = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
