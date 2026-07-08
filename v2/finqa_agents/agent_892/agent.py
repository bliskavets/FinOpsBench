import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed by test harness
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific toolbox (augmented) – wrap every function we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_accounts,
    get_account_id_exact,
    get_fiscal_year_id,
    list_entry_types,
    get_rollforward_amount,
    get_percentage_change,
    get_expense_amount,
    list_all_accounts,
)

###############################################################################
# Tool wrappers – each must have a *complete* Google-style docstring ##########
###############################################################################


@_make_tool
def search_accounts_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search for accounts whose names contain a keyword (case-insensitive).

    Args:
        keyword: Sub-string to look for within account names (case insensitive).

    Returns:
        A list of tuples ``(account_id, account_name)`` matching the keyword.
    """

    return search_accounts(keyword)


@_make_tool
def get_account_id_exact_tool(account_name: str) -> Optional[int]:
    """Retrieve the internal ID for an account with an *exact* name match.

    Args:
        account_name: Full account name that must match exactly.

    Returns:
        The internal ``account_id`` if found, otherwise ``None``.
    """

    return get_account_id_exact(account_name)


@_make_tool
def get_fiscal_year_id_tool(year: int) -> Optional[int]:
    """Convert a calendar year to the DB's ``fiscal_year_id`` surrogate key.

    Args:
        year: Calendar year (e.g. ``2017``).

    Returns:
        The internal ``fiscal_year_id`` or ``None`` if the year is absent.
    """

    return get_fiscal_year_id(year)


@_make_tool
def list_entry_types_tool(account_id: int, fiscal_year_id: int) -> List[str]:
    """List which roll-forward entry types exist for an account in a year.

    Args:
        account_id: Internal identifier of the account.
        fiscal_year_id: Internal identifier of the fiscal year.

    Returns:
        A list of entry-type strings (e.g. ``["beginning", "ending"]``).
    """

    return list_entry_types(account_id, fiscal_year_id)


@_make_tool
def get_rollforward_amount_tool(
    account_id: int, fiscal_year_id: int, entry_type: str
) -> Optional[int]:
    """Fetch a single roll-forward amount (in USD *thousands*).

    Args:
        account_id: Internal identifier of the account.
        fiscal_year_id: Internal identifier of the fiscal year.
        entry_type: One of ``"beginning"``, ``"expense"`` or ``"ending"``.

    Returns:
        The numeric amount (int) in USD thousands, or ``None`` if missing.
    """

    return get_rollforward_amount(account_id, fiscal_year_id, entry_type)


@_make_tool
def get_percentage_change_tool(begin_amount: int, end_amount: int) -> str:
    """Compute the percentage change between two amounts.

    Args:
        begin_amount: Starting balance (denominator).
        end_amount: Ending balance.

    Returns:
        Percentage change rounded to one decimal place, suffixed with '%'.
    """

    return get_percentage_change(begin_amount, end_amount)


# -------------------------- Distractor / auxiliary --------------------------


@_make_tool
def get_expense_amount_tool(account_id: int, fiscal_year_id: int) -> Optional[int]:
    """Return the 'expense' (or benefit) line item for a roll-forward.

    Args:
        account_id: Internal identifier of the account.
        fiscal_year_id: Internal identifier of the fiscal year.

    Returns:
        The 'expense' amount in USD thousands, or ``None`` if absent.
    """

    return get_expense_amount(account_id, fiscal_year_id)


@_make_tool
def list_all_accounts_tool() -> List[str]:
    """List the names of *all* accounts in the database (mostly distraction).

    Returns:
        A list of account names (strings) sorted alphabetically.
    """

    return list_all_accounts()


###############################################################################
# Build the ToolCallingAgent ##################################################
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired up with the toolbox above.

    Args:
        model_name: Identifier of the chat-completion model to call.
        api_key: Provider API key (if required by the runtime env).
        api_base: Optional custom base URL for the model endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for use.
    """

    tool_objs: List[Tool] = [
        search_accounts_tool,
        get_account_id_exact_tool,
        get_fiscal_year_id_tool,
        list_entry_types_tool,
        get_rollforward_amount_tool,
        get_percentage_change_tool,
        # – distractors –
        get_expense_amount_tool,
        list_all_accounts_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


###############################################################################
# Helper for JSON serialisation of ChatMessage-like objects ###################
###############################################################################

def _serialise_messages(raw_messages: List[Any]) -> List[dict]:
    """Convert ChatMessage (or similar) objects to plain serialisable dicts."""
    serialised: List[dict] = []
    for m in raw_messages:
        # Common attrs in smolagents ChatMessage: role, content, name, tool
        if hasattr(m, "to_dict"):
            serialised.append(m.to_dict())  # type: ignore[arg-type]
        else:
            # Fallback – build dict manually
            msg_dict = {
                "type": m.__class__.__name__,
                "repr": str(m),
            }
            for attr in ("role", "content", "name", "tool"):
                if hasattr(m, attr):
                    msg_dict[attr] = getattr(m, attr)
            serialised.append(msg_dict)
    return serialised


###############################################################################
# CLI entry point #############################################################
###############################################################################

def main() -> None:
    """Run the agent on the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model ID.")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="Provider API key.")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom API base URL, if any.")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs (with safe JSON serialisation)
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
