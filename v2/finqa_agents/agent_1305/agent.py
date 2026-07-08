import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# smolagents dependency (the evaluation environment is expected to have this)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set built earlier)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_fiscal_years,
    list_account_types,
    get_account_id,
    get_balance_by_account,
    get_balances_for_year,
    get_fx_rate,
    get_total_liabilities,
)

###############################################################################
#                            ──  TOOL WRAPPERS  ──                           #
# Every helper is wrapped with the @tool decorator so that the LLM can make  #
# JSON-style function calls.  Each docstring **must** document *all* params  #
# for smolagents to derive an accurate JSON schema.                          #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:  # type: ignore[valid-type]
    """Return every fiscal year available in the dataset.

    Returns:
        A list of integers representing fiscal years (e.g., ``[2012, 2013]``).
    """
    return list_fiscal_years()


@_make_tool
def list_account_types_tool() -> List[str]:  # type: ignore[valid-type]
    """Return the names of all balance-sheet account types.

    Returns:
        A list of strings such as ``["cash_and_cash_equivalents", "loans_receivable"]``.
    """
    return list_account_types()


@_make_tool
def get_account_id_tool(year: int, account_type_name: str) -> int:
    """Resolve the primary-key (*account_id*) for a given year + account-type.

    Args:
        year: Fiscal year of interest (e.g., ``2013``).
        account_type_name: The value from ``account_types.name`` (e.g.,
            ``"cash_and_cash_equivalents"``).

    Returns:
        The integer *id* of the matching row in the ``accounts`` table.
    """
    return get_account_id(year, account_type_name)


@_make_tool
def get_balance_by_account_tool(account_id: int, balance_type: str = "ending") -> float:
    """Return the balance, in billions of USD, for the specified account.

    Args:
        account_id: Primary-key identifier obtained from ``get_account_id``.
        balance_type: Which balance to fetch – ``"ending"``, ``"beginning"`` or
            ``"average"``.  Defaults to ``"ending"``.

    Returns:
        A float representing the requested balance expressed in **billions** of
        U.S. dollars.
    """
    return get_balance_by_account(account_id, balance_type)


@_make_tool
def get_balances_for_year_tool(year: int, balance_type: str = "ending") -> Dict[str, float]:  # type: ignore[valid-type]
    """Return *all* account balances for a given year.

    Args:
        year: Fiscal year to query (e.g., ``2014``).
        balance_type: Which balance to fetch – ``"ending"`` (default),
            ``"beginning"`` or ``"average"``.

    Returns:
        A mapping ``{account_type_name: balance_bln}`` where each balance is in
        billions of USD.
    """
    return get_balances_for_year(year, balance_type)

###############################################################################
# Distractor / auxiliary tools (not required for the shortest reasoning path)
###############################################################################


@_make_tool
def get_fx_rate_tool(year: int, currency: str = "EUR") -> float:
    """Return the stored USD/FX spot-rate for a currency.

    Args:
        year: Fiscal year (e.g., ``2012``).
        currency: ISO currency code (default is ``"EUR"``).

    Returns:
        The FX rate as a float.  Purely auxiliary – not needed for this task.
    """
    return get_fx_rate(year, currency)


@_make_tool
def get_total_liabilities_tool(year: int) -> float:
    """Return the *total liabilities* ending balance for a fiscal year.

    Args:
        year: Fiscal year (e.g., ``2014``).

    Returns:
        Ending *total liabilities* in billions of USD.  Provided as a decoy.
    """
    return get_total_liabilities(year)


###############################################################################
#                           ──  AGENT FACTORY  ──                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to all wrapper tools.

    Args:
        model_name: OpenAI chat-model ID passed to ``OpenAIModel``.
        api_key: Optional API key if required by the backend.
        api_base: Optional custom API URL.

    Returns:
        An instance of ``ToolCallingAgent`` ready for inference.
    """

    tool_objects = [
        # Core tools required for the optimal reasoning chain
        list_fiscal_years_tool,
        list_account_types_tool,
        get_account_id_tool,
        get_balance_by_account_tool,
        get_balances_for_year_tool,
        # Auxiliary / distractor tools
        get_fx_rate_tool,
        get_total_liabilities_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity so reasoning & tool calls are exposed
        return_full_result=True,
    )


###############################################################################
#                            ──  CLI ENTRY  ──                               #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()