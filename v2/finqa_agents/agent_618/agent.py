import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents                                              
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from e

# ---------------------------------------------------------------------------
# Domain-level functions (imported from our augmented tool layer)              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    find_category_id,
    fuzzy_find_categories,
    get_severance_expense_amount,
    get_severance_expense,
    get_misc_expense,
    get_benefit_payment_row,
    compute_percentage,
)

###############################################################################
# Tool wrappers – every wrapper **must** include parameter descriptions       #
###############################################################################

@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return every expense-category name stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of category names (case preserved).
    """
    return list_all_expense_categories()


@_make_tool
def find_category_id_tool(category_name: str) -> int:
    """Translate *category_name* into its internal numeric identifier.

    Args:
        category_name (str): Expense category name. Comparison is case-insensitive.

    Returns:
        int: The primary-key ``id`` associated with *category_name*.
    """
    return find_category_id(category_name)


@_make_tool
def fuzzy_find_categories_tool(keyword: str) -> List[Tuple[int, str]]:
    """Return every category whose name contains *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to search for within category names.

    Returns:
        List[Tuple[int, str]]: Sorted list of ``(id, name)`` tuples.
    """
    return fuzzy_find_categories(keyword)


@_make_tool
def get_severance_expense_amount_tool(year: int, category_id: int) -> float:
    """Return the severance amount (in thousands USD) for *(year, category_id).* 

    Args:
        year (int): Fiscal year to query, e.g. ``2009``.
        category_id (int): Numeric identifier from :pyfunc:`find_category_id_tool`.

    Returns:
        float: Amount in thousands of U.S. dollars.
    """
    return get_severance_expense_amount(year, category_id)


@_make_tool
def get_severance_expense_tool(year: int, category_name: str) -> float:
    """Convenience wrapper that resolves *category_name* internally and returns the amount.

    Args:
        year (int): Fiscal year of interest.
        category_name (str): Human-readable category name (case-insensitive).

    Returns:
        float: Amount in thousands of U.S. dollars.
    """
    return get_severance_expense(year, category_name)


@_make_tool
def get_misc_expense_tool(year: int, expense_type: str) -> float:
    """Return a miscellaneous (and usually irrelevant) expense figure.

    Args:
        year (int): Fiscal year to query.
        expense_type (str): Expense type (e.g. ``"travel"``).

    Returns:
        float: Amount in thousands of U.S. dollars.
    """
    return get_misc_expense(year, expense_type)


@_make_tool
def get_benefit_payment_row_tool(year: int) -> Dict[str, float]:
    """Return benefit-payment data for the requested *year* (distractor).

    Args:
        year (int): Fiscal year to query.

    Returns:
        Dict[str, float]: Mapping with keys ``benefit_payments``, ``expected_subsidy`` and ``net_benefit``.
    """
    return get_benefit_payment_row(year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Convert the ratio ``part / whole`` into a human-readable percentage string.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio. Must be non-zero.
        decimals (int, optional): Number of decimal places to include. Defaults to ``1``.

    Returns:
        str: Formatted percentage string such as ``"2.6%"``.
    """
    return compute_percentage(part, whole, decimals)


# ---------------------------------------------------------------------------
# Helper to build a ready-to-run ToolCallingAgent                             
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to all available tools.

    Args:
        model_name (str, optional): Chat model identifier. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the chosen provider.
        api_base (str, optional): Alternate API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for :pyfunc:`run`.
    """

    tool_objects = [
        list_all_expense_categories_tool,
        find_category_id_tool,
        fuzzy_find_categories_tool,
        get_severance_expense_amount_tool,
        get_severance_expense_tool,
        get_misc_expense_tool,        # distraction
        get_benefit_payment_row_tool, # distraction
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # capture reasoning for verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point                                                        
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file where the agent's reasoning will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name to use via smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the chosen LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # Extract answer and full trace
    final_answer: str = agent_result.output.strip()
    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }

    # 3️⃣  Persist both outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
