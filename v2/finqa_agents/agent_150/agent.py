import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# smolagents – the lightweight function-calling framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError:  # pragma: no cover – evaluation environment must supply
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific raw Python functions from our augmented tool set
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id,
    find_account_id,
    get_year_end_balance,
    compute_cash_flow_effect,
    get_account_type,
    total_revenue_for_year,
)

###############################################################################
#                             Tool wrappers                                   #
# Each wrapper adds an OpenAI-functions-compatible schema via the @_tool       #
# decorator.  The **return type hint is mandatory** for smolagents, otherwise  #
# it raises TypeHintParsingException (the error we are fixing here).          #
###############################################################################


@_tool
def find_company_id_tool(company_name: str) -> Optional[int]:  # noqa: D401
    """Return the internal identifier of *company_name*.

    Args:
        company_name: The full legal name of the company (case-sensitive).

    Returns:
        The integer ``company_id`` if the company exists, otherwise ``null``.
    """

    return find_company_id(company_name)


@_tool
def find_account_id_tool(company_id: int, account_name: str) -> Optional[int]:  # noqa: D401
    """For *company_id*, return the identifier of *account_name*.

    Args:
        company_id: Numeric identifier obtained from ``find_company_id``.
        account_name: Exact account name to look up (e.g. "Money Pool").

    Returns:
        The integer ``account_id`` if found, else ``null``.
    """

    return find_account_id(company_id, account_name)


@_tool
def get_year_end_balance_tool(company_id: int, account_id: int, year: int) -> Optional[int]:  # noqa: D401
    """Fetch the 31-December balance (thousands USD) for the requested triple.

    Args:
        company_id: Company identifier.
        account_id: Financial-account identifier.
        year: Fiscal year (e.g. 2016).

    Returns:
        Signed integer balance in thousands. Positive → receivable; negative → payable.
    """

    return get_year_end_balance(company_id, account_id, year)


@_tool
def compute_cash_flow_effect_tool(old_balance_thousands: int, new_balance_thousands: int) -> int:  # noqa: D401,E501
    """Translate the change in a working-capital account into its cash-flow impact.

    Args:
        old_balance_thousands: Prior-year balance (thousands of dollars).
        new_balance_thousands: Current-year balance (thousands of dollars).

    Returns:
        Cash-flow impact in thousands (negative = use of cash; positive = source of cash).
    """

    return compute_cash_flow_effect(old_balance_thousands, new_balance_thousands)


# ----------------------------- supplementary / distractor wrappers ---------

@_tool
def get_account_type_tool(account_id: int) -> Optional[str]:  # noqa: D401
    """Return whether *account_id* is an ASSET or a LIABILITY.

    Args:
        account_id: Financial-account identifier.

    Returns:
        ``"ASSET"`` or ``"LIABILITY"`` (or ``null`` if unknown).
    """

    return get_account_type(account_id)


@_tool
def total_revenue_for_year_tool(company_id: int, fiscal_year: int) -> int:  # noqa: D401
    """Aggregate quarterly revenue to a full-year figure (thousands USD).

    Args:
        company_id: Company identifier.
        fiscal_year: Year for which revenue should be aggregated.

    Returns:
        Integer revenue in thousands of dollars.
    """

    return total_revenue_for_year(company_id, fiscal_year)

###############################################################################
#                      Agent construction helper                              #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our financial tools."""

    tool_objects = [
        find_company_id_tool,
        find_account_id_tool,
        get_year_end_balance_tool,
        compute_cash_flow_effect_tool,
        get_account_type_tool,          # distraction tool
        total_revenue_for_year_tool,    # distraction tool
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                CLI                                          #
###############################################################################

def main() -> None:
    """Run the agent with the supplied prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the tool-calling financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist answer and verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
