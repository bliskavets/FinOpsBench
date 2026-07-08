import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – eval environment must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py) ---------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_id,
    list_statement_years,
    get_line_item_value,
    sum_quarterly_amount,
    calculate_percentage_change,
)

###############################################################################
# Wrap each helper with @tool so the LM can call it.  Doc-strings MUST include
# parameter descriptions so that smolagents can build a JSON schema.
###############################################################################

@_make_tool
def list_companies_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return a list of companies in the synthetic database.

    Returns:
        List[Dict[str, Any]]: Each element contains `company_id`, `ticker`,
        and `company_name`.
    """

    return list_companies()


@_make_tool
def find_company_id_tool(company_identifier: str) -> int:  # noqa: D401
    """Return the internal numeric *company_id* given a ticker or company name.

    Args:
        company_identifier (str): The company's ticker symbol (e.g. "CE") **or**
            its full name (e.g. "Celanese").  Matching is case-insensitive.

    Returns:
        int: Internal primary-key identifying that company in the DB.
    """

    return find_company_id(company_identifier)


@_make_tool
def list_statement_years_tool(company_id: int) -> List[int]:  # noqa: D401
    """List fiscal years for which the company has an annual statement.

    Args:
        company_id (int): Numeric ID obtained from `find_company_id`.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. `[2015, 2016, 2017]`).
    """

    return list_statement_years(company_id)


@_make_tool
def get_line_item_value_tool(company_id: int, fiscal_year: int, line_label: str) -> float:  # noqa: D401
    """Fetch the value (in millions) for a specific line item within a fiscal year.

    Args:
        company_id (int): Numeric ID of the company.
        fiscal_year (int): Four-digit fiscal year, e.g. 2016.
        line_label (str): The exact line label – e.g. "Research and Development Expense".

    Returns:
        float: Monetary amount expressed in **millions** of the statement currency.
    """

    return get_line_item_value(company_id, fiscal_year, line_label)


@_make_tool
def sum_quarterly_amount_tool(company_id: int, fiscal_year: int, line_label: str) -> float:  # noqa: D401
    """Sum quarterly values for a line label across all four quarters.

    Args:
        company_id (int): Numeric company ID.
        fiscal_year (int): Fiscal year to aggregate.
        line_label (str): Currently only "Research and Development Expense" supported.

    Returns:
        float: Total amount (in millions) across the four quarters.
    """

    return sum_quarterly_amount(company_id, fiscal_year, line_label)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline amount.
        new_value (float): New amount to compare against the baseline.

    Returns:
        float: Percentage change – negative means a decrease.
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Helper that instantiates a ToolCallingAgent with the above tools ------------
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create and return the smolagents ToolCallingAgent wired to our finance tools."""

    tool_registry = [
        list_companies_tool,
        find_company_id_tool,
        list_statement_years_tool,
        get_line_item_value_tool,
        sum_quarterly_amount_tool,
        calculate_percentage_change_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point -------------------------------------------------------------
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent on a system prompt.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning / tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var also accepted)")
    parser.add_argument("--api_base", default=None, help="OpenAI custom API base URL (if any)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and execute
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload = {
        "answer": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()