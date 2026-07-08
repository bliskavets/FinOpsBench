import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as e:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed to run the agent. Install via `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific tool functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_account_id_by_name,
    get_quarterly_expense,
    compute_total_from_quarters,
    calculate_percentage_change,
    list_companies,
    get_random_expense_samples,
)

###############################################################################
# Wrap each domain function with smolagents' @tool decorator.  IMPORTANT: every
# tool must have explicit *return-type annotations* so that JSON schemas can be
# inferred correctly by smolagents.
###############################################################################

@_make_tool
def get_company_id_by_name_tool(company_name: str) -> str:
    """Return the internal ``company_id`` of the specified company.

    Args:
        company_name: Full legal company name (e.g. "Under Armour, Inc.").

    Returns:
        The short ticker-like identifier used in the DB (e.g. "UA").
    """
    return get_company_id_by_name(company_name)


@_make_tool
def get_account_id_by_name_tool(account_name: str) -> str:
    """Return the internal ``account_id`` corresponding to an account name.

    Args:
        account_name: Human-readable account label (e.g. "Rent Expense (SG&A)").

    Returns:
        The compact account identifier stored in the DB (e.g. "RENT").
    """
    return get_account_id_by_name(account_name)


@_make_tool
def get_quarterly_expense_tool(company_id: str, account_id: str, fiscal_year: int) -> List[float]:
    """Retrieve four quarterly expense values (in millions of USD).

    Args:
        company_id: Short identifier of the company (e.g. "UA").
        account_id: Short identifier of the SG&A account (e.g. "RENT").
        fiscal_year: Four-digit fiscal year (e.g. 2016).

    Returns:
        A list of exactly four floats ordered Q1→Q4.
    """
    return get_quarterly_expense(company_id, account_id, fiscal_year)


@_make_tool
def compute_total_from_quarters_tool(quarterly_amounts: List[float]) -> float:
    """Sum four quarterly amounts to a single annual total.

    Args:
        quarterly_amounts: List of four floats (millions of USD).

    Returns:
        Annual total rounded to two decimal places.
    """
    return compute_total_from_quarters(quarterly_amounts)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline amount (millions of USD).
        new_value: Current amount (millions of USD).

    Returns:
        Rounded whole-number percent change expressed as a string with a "%" sign, e.g. "31%".
    """
    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Extra / distraction tools – available but not required for the optimal plan
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """List all company names present in the database.

    Args:
        None

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_companies()


@_make_tool
def get_random_expense_samples_tool(account_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Return random SG&A expense rows (mainly for exploratory purposes).

    Args:
        account_id: Account identifier to sample from (e.g. "RENT").
        limit: Maximum number of random rows to return (default 5).

    Returns:
        List of dictionaries describing random quarterly expense rows.
    """
    return get_random_expense_samples(account_id, limit)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to our finance-domain tools.

    Args:
        model_name: Identifier of the OpenAI-compatible chat model to use.
        api_key:    API key for the LLM endpoint.
        api_base:   Optional custom base URL for the endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance.
    """

    tools = [
        # Core tools
        get_company_id_by_name_tool,
        get_account_id_by_name_tool,
        get_quarterly_expense_tool,
        compute_total_from_quarters_tool,
        calculate_percentage_change_tool,
        # Distraction tools
        list_companies_tool,
        get_random_expense_samples_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # allow generous reasoning depth
        verbosity_level=20,  # include reasoning chain in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the financial QA agent (rent-expense question)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the LLM")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    parser.add_argument("--output", required=True, help="File where the final answer (plain text) will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="File where the agent's full reasoning / tool-call transcript will be stored as JSON",
    )
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build tool-enabled agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent
    run_result = agent.run(system_prompt)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "final_output": run_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
