import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_company_names,
    get_company_income_statement,
    list_income_statement_line_items,
    get_numeric_value,
    calculate_percentage_ratio,
    format_ratio_as_percentage,
    get_random_metric,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function below *must* have a docstring that documents
# each parameter, otherwise `smolagents` will fail when generating the JSON
# schema for function-calling.
# ---------------------------------------------------------------------------


@_make_tool
def search_company_names_tool(keyword: str) -> List[str]:  # type: ignore[valid-type]
    """Find company names containing a given keyword.

    Args:
        keyword: Sub-string to search for (case-insensitive).

    Returns:
        A list of company names whose *full* name contains the supplied keyword.
    """
    return search_company_names(keyword)


@_make_tool
def get_company_income_statement_tool(company_name: str) -> int:  # type: ignore[valid-type]
    """Get the identifier of a company's income statement.

    Args:
        company_name: The **exact** company name (case-insensitive).

    Returns:
        The internal integer identifier that represents the company’s income
        statement.  This ID can be passed to other tools for line-item queries.
    """
    return get_company_income_statement(company_name)


@_make_tool
def list_income_statement_line_items_tool(statement_id: int) -> List[str]:  # type: ignore[valid-type]
    """List all line-item names for an income statement.

    Args:
        statement_id: Identifier returned by `get_company_income_statement`.

    Returns:
        A list of textual descriptions for every line item in the statement.
    """
    return list_income_statement_line_items(statement_id)


@_make_tool
def get_numeric_value_tool(statement_id: int, line_item_name: str, fiscal_year: int) -> float:  # type: ignore[valid-type]
    """Retrieve the numeric value for a specific line-item / year.

    Args:
        statement_id: Income-statement identifier.
        line_item_name: Exact text description of the desired line item.
        fiscal_year: Four-digit fiscal year (e.g. 2008).

    Returns:
        The numeric value stored in the database for that (statement, line
        item, year) triple, expressed in the original units (USD).
    """
    return get_numeric_value(statement_id, line_item_name, fiscal_year)


@_make_tool
def calculate_percentage_ratio_tool(numerator: float, denominator: float) -> float:  # type: ignore[valid-type]
    """Calculate *numerator / denominator* expressed as a percentage.

    Args:
        numerator: The value that goes on the top of the fraction.
        denominator: The value that goes on the bottom of the fraction (must
            not be zero).

    Returns:
        The ratio multiplied by 100 (e.g. 0.949 ➔ 94.9).
    """
    return calculate_percentage_ratio(numerator, denominator)


@_make_tool
def format_ratio_as_percentage_tool(value: float, decimals: int = 1) -> str:  # type: ignore[valid-type]
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage (e.g. 94.9).
        decimals: Number of decimal places to include (default = 1).

    Returns:
        The formatted percentage string, e.g. "94.9%".
    """
    return format_ratio_as_percentage(value, decimals)


@_make_tool
def get_random_metric_tool(company_name: str, year: int) -> float:  # type: ignore[valid-type]
    """Return a random, *irrelevant* metric value (distractor tool).

    Args:
        company_name: Exact company name.
        year: Fiscal year of interest.

    Returns:
        A pseudo-random float unrelated to the primary task.  Provided only to
        increase the search space for the agent.
    """
    return get_random_metric(company_name, year)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a `ToolCallingAgent` wired to the tools defined above.

    Args:
        model_name: Name/ID of the chat model (OpenAI-compatible).
        api_key: API key for the model provider.
        api_base: Optional custom API base URL.

    Returns:
        Configured `ToolCallingAgent` ready to execute.
    """

    tool_objs = [
        search_company_names_tool,
        get_company_income_statement_tool,
        list_income_statement_line_items_tool,
        get_numeric_value_tool,
        calculate_percentage_ratio_tool,
        format_ratio_as_percentage_tool,
        get_random_metric_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File in which the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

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