import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# smolagents dependency (assumed to exist in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the *augmented* toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_companies_by_keyword,
    get_accounts_for_company,
    filter_accounts_by_type,
    get_balances_for_account,
    filter_payables,
    sum_amounts,
    # --- decoys -----------------------------------------------------------
    get_credit_facility_limits,
    list_all_account_types,
)

###############################################################################
#                                T O O L S                                   #
###############################################################################
# Each helper below is wrapped with the `@tool` decorator so that smolagents   #
# can expose it to the LLM together with an *accurate* JSON schema.  All type #
# hints purposely avoid `typing.Any` so that the generated schema contains the #
# required "items" definition for array parameters (otherwise OpenAI rejects  #
# the request with HTTP 400).                                                 #
###############################################################################


@_make_tool
def list_companies_tool() -> List[Tuple[int, str]]:
    """Return every company stored in the database.

    Returns:
        List[Tuple[int, str]]: ``(company_id, company_name)`` pairs.
    """
    return list_companies()


@_make_tool
def find_companies_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search for companies whose names contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for in company names.

    Returns:
        Matching ``(company_id, company_name)`` rows.
    """
    return find_companies_by_keyword(keyword)


@_make_tool
def get_accounts_for_company_tool(company_id: int) -> List[Tuple[int, str]]:
    """List every account that belongs to a specific company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        ``(account_id, account_name)`` pairs.
    """
    return get_accounts_for_company(company_id)


@_make_tool
def filter_accounts_by_type_tool(
    accounts: List[Tuple[int, str]],
    account_keyword: str,
) -> List[Tuple[int, str]]:
    """Keep only accounts whose names include *account_keyword*.

    Args:
        accounts: A list of ``(account_id, account_name)`` tuples – ideally
            produced by ``get_accounts_for_company_tool``.
        account_keyword: Sub-string that must appear in the account name
            (case-insensitive), e.g. ``"money_pool"``.

    Returns:
        Filtered ``(account_id, account_name)`` rows.
    """
    # The LLM may pass loosely-typed JSON values.  Attempt to coerce them into
    # the expected ``Tuple[int, str]`` shape before delegating to the helper.
    normalised: List[Tuple[int, str]] = []
    for entry in accounts:
        try:
            # Accept either list/tuple [id, name] or dict mapping
            if isinstance(entry, (list, tuple)) and len(entry) >= 2:
                acc_id, acc_name = int(entry[0]), str(entry[1])
            elif isinstance(entry, dict):
                # common keys "0"/"1" or "id"/"name"
                acc_id = int(entry.get("0") or entry.get("id"))
                acc_name = str(entry.get("1") or entry.get("name"))
            else:
                continue
            normalised.append((acc_id, acc_name))
        except Exception:
            continue

    return filter_accounts_by_type(normalised, account_keyword)


@_make_tool
def get_balances_for_account_tool(
    account_id: int,
    start_year: int,
    end_year: int,
) -> List[Tuple[int, int]]:
    """Retrieve yearly balances for *one* account between two fiscal years.

    Args:
        account_id: Identifier of the account.
        start_year: First year, inclusive (e.g., 2015).
        end_year: Last year, inclusive (e.g., 2017). Must be ≥ ``start_year``.

    Returns:
        ``(year, amount_thousands)`` rows ordered by year.
    """
    return get_balances_for_account(account_id, start_year, end_year)


@_make_tool
def filter_payables_tool(balances: List[Tuple[int, int]]) -> List[int]:
    """Keep only *payables* (negative amounts) and convert them to positives.

    Args:
        balances: Rows of ``(year, amount_thousands)`` as produced by
            ``get_balances_for_account_tool``.

    Returns:
        Absolute values of the payable amounts.
    """
    return filter_payables(balances)


@_make_tool
def sum_amounts_tool(values: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        values: Numbers to add together.

    Returns:
        The sum of the supplied numbers.
    """
    return sum_amounts(values)


# ---------------------------------------------------------------------------
# Decoy / non-essential tools – included to add complexity ------------------
# ---------------------------------------------------------------------------

@_make_tool
def get_credit_facility_limits_tool(company_id: int) -> List[Tuple[str, int]]:
    """Return credit-facility limits for a company.  (Decoy – not required)."""
    return get_credit_facility_limits(company_id)


@_make_tool
def list_all_account_types_tool() -> List[str]:
    """List all distinct account types present in the DB (decoy)."""
    return list_all_account_types()


###############################################################################
#                          A G E N T   B U I L D E R                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to the toolbox above."""

    toolbox: List[Tool] = [
        list_companies_tool,
        find_companies_by_keyword_tool,
        get_accounts_for_company_tool,
        filter_accounts_by_type_tool,
        get_balances_for_account_tool,
        filter_payables_tool,
        sum_amounts_tool,
        # --- decoys ------------------------------------------------------
        get_credit_facility_limits_tool,
        list_all_account_types_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolbox,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                    MAIN                                    #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and store the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI-compatible base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist the verbose reasoning / tool-call history for debugging
    serialisable_messages: List[Any] = []
    for msg in result.messages:
        try:
            serialisable_messages.append(msg.model_dump())  # type: ignore[attr-defined]
        except Exception:
            serialisable_messages.append(str(msg))

    debug_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(debug_payload, indent=2))


if __name__ == "__main__":
    main()
