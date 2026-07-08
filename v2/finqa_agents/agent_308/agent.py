import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years,
    list_categories,
    get_category_id,
    get_expense_id,
    get_total_expense_amount,
    list_expense_components,
    get_component_amount,
    get_random_component,
)

# ---------------------------------------------------------------------------
# smolagents tool wrappers – ***docstrings MUST describe arguments & returns***
# ---------------------------------------------------------------------------

@_tool
def list_years_tool() -> List[int]:
    """Return all fiscal years present in the database.

    Returns:
        List[int]: A list of fiscal-year integers sorted in ascending order.
    """
    return list_years()


@_tool
def list_categories_tool() -> List[str]:
    """Return every distinct expense-category name.

    Returns:
        List[str]: Alphabetically sorted category names (e.g. "amortization").
    """
    return list_categories()


@_tool
def get_category_id_tool(category_name: str) -> int:
    """Resolve an expense-category name to its internal identifier.

    Args:
        category_name (str): Category label such as "amortization".

    Returns:
        int: Primary-key id from *expense_categories* table.
    """
    return get_category_id(category_name)


@_tool
def get_expense_id_tool(year: int, category_name: str) -> int:
    """Return the unique *expenses.id* for a (year, category) pair.

    Args:
        year (int): Fiscal year to search – e.g. 2013.
        category_name (str): Category label, case-insensitive.

    Returns:
        int: Primary-key id from *expenses* table.
    """
    return get_expense_id(year, category_name)


@_tool
def get_total_expense_amount_tool(expense_id: int) -> float:
    """Fetch the total amount (USD millions) recorded for an *expenses* row.

    Args:
        expense_id (int): Identifier obtained from ``get_expense_id_tool``.

    Returns:
        float: Total amount in *millions* of USD.
    """
    return get_total_expense_amount(expense_id)


@_tool
def list_expense_components_tool(expense_id: int) -> List[Tuple[int, str, float]]:
    """List breakdown components for a given expense row.

    Args:
        expense_id (int): Identifier obtained from ``get_expense_id_tool``.

    Returns:
        List[Tuple[int, str, float]]: Tuples of *(component_id, name, amount_million)*.
    """
    return list_expense_components(expense_id)


@_tool
def get_component_amount_tool(expense_id: int, keyword: str) -> float:
    """Return the amount for the first component whose description contains *keyword*.

    Args:
        expense_id (int): Identifier from ``get_expense_id_tool``.
        keyword (str): Case-insensitive substring to search for (e.g. "term c-2").

    Returns:
        float: Component amount in millions of USD.
    """
    return get_component_amount(expense_id, keyword)


@_tool
def get_random_component_tool(year: int, category_name: str) -> Tuple[str, float]:
    """Return a random component for exploratory purposes (mostly a distraction).

    Args:
        year (int): Fiscal year.
        category_name (str): Expense category label.

    Returns:
        Tuple[str, float]: *(component_name, amount_million)* pair selected at random.
    """
    return get_random_component(year, category_name)


# ---------------------------------------------------------------------------
# Helper to construct the smolagents `ToolCallingAgent`
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the finance-domain tools.

    Args:
        model_name (str): Chat-model identifier (e.g. ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): OpenAI-compatible API key.
        api_base (Optional[str]): Custom API base URL (optional).

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=[
            list_years_tool,
            list_categories_tool,
            get_category_id_tool,
            get_expense_id_tool,
            get_total_expense_amount_tool,
            list_expense_components_tool,
            get_component_amount_tool,
            get_random_component_tool,
        ],
        model=model,
        return_full_result=True,
        max_steps=12,
        verbosity_level=20,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    """Execute the agent on a provided system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning & tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI / compatible API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output if hasattr(result, "output") else str(result)
    verbose_payload = {
        "output": final_answer,
        "messages": getattr(result, "messages", []),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
