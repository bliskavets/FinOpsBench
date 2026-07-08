import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External deps – smolagents
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific python functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_ids,
    get_fiscal_year_id,
    list_line_items_by_category,
    get_amount_thousands_usd,
    get_company_amount,
    list_liabilities_for_year,
)

# ---------------------------------------------------------------------------
# Wrap the raw functions as smolagents Tool objects.  The docstrings MUST list
# every argument so that *smolagents* can derive a JSON schema without errors.
# ---------------------------------------------------------------------------


@_make_tool
def find_company_ids_tool(partial_name: str) -> List[Tuple[int, str]]:  # noqa: D401
    """Return all companies whose name contains *partial_name*.

    Args:
        partial_name: Sub-string to search for (case-insensitive).

    Returns:
        A list of tuples ``(company_id, company_name)`` that match.
    """
    return find_company_ids(partial_name)


@_make_tool
def get_fiscal_year_id_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Get the *fiscal_year_id* for a given company and calendar year.

    Args:
        company_id: The numeric identifier of the company (see ``find_company_ids``).
        year: Four-digit calendar year (e.g., ``2012``).

    Returns:
        The internal database identifier (integer) of that fiscal year row.
    """
    return get_fiscal_year_id(company_id, year)


@_make_tool
def list_line_items_by_category_tool(category_name: str) -> List[str]:  # noqa: D401
    """List disclosure line-items that belong to the given *category*.

    Args:
        category_name: The high-level grouping (e.g. ``"Tax Related Assets"``).

    Returns:
        A list of line-item names that fall under this category.
    """
    return list_line_items_by_category(category_name)


@_make_tool
def get_amount_thousands_usd_tool(fiscal_year_id: int, line_item_name: str) -> int:  # noqa: D401
    """Fetch a reported amount, expressed in *thousands* of U.S. dollars.

    Args:
        fiscal_year_id: Identifier obtained via ``get_fiscal_year_id``.
        line_item_name: Exact disclosure line-item name.

    Returns:
        The amount as an integer (thousands of USD).
    """
    return get_amount_thousands_usd(fiscal_year_id, line_item_name)


@_make_tool
def get_company_amount_tool(company_name: str, year: int, line_item_name: str) -> int:  # noqa: D401
    """Convenience wrapper that returns an amount in one hop.

    Args:
        company_name: Company name (case-insensitive; exact or partial).
        year: Calendar year (e.g., ``2012``).
        line_item_name: Disclosure line-item to fetch.

    Returns:
        The requested amount, in thousands USD.
    """
    return get_company_amount(company_name, year, line_item_name)


@_make_tool
def list_liabilities_for_year_tool(company_name: str, year: int) -> List[Tuple[str, int]]:  # noqa: D401
    """List liability line-items – included as a distraction tool.

    Args:
        company_name: Company name to query.
        year: Calendar year to query.

    Returns:
        A list of tuples ``(line_item_name, amount_thousands_usd)``.
    """
    return list_liabilities_for_year(company_name, year)


# ---------------------------------------------------------------------------
# Helper – build the agent object wired to the wrapped tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* with our toolset.

    Args:
        model_name: Chat-model identifier for the OpenAI backend.
        api_key: Optional OpenAI API key.
        api_base: Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` instance ready to run.
    """

    tools = [
        find_company_ids_tool,
        get_fiscal_year_id_tool,
        list_line_items_by_category_tool,
        get_amount_thousands_usd_tool,
        get_company_amount_tool,
        list_liabilities_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # generous limit
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save the results."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    # Save verbose info – ensure everything is JSON serialisable
    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
