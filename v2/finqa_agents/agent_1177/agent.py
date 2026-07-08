import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_all_earnings_categories,
    get_category_id,
    get_earnings_amount,
    get_total_stock_comp,
    compare_amounts_is_first_greater,
    get_raw_stock_comp_records,
)

###############################################################################
#                           Tool wrappers                                     #
###############################################################################
# NOTE: Every function wrapped with @_make_tool *must* include an explicit     #
#       return-type annotation so that smolagents can derive a JSON schema.    #
###############################################################################


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return all company names present in the synthetic dataset.

    Returns:
        List[str]: A list of company names.
    """
    return list_company_names()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* to its internal numeric identifier.

    Args:
        company_name (str): The full company name (case-insensitive).
    Returns:
        int: The corresponding ``company_id``.
    """
    return get_company_id(company_name)


@_make_tool
def list_all_earnings_categories_tool() -> List[str]:
    """List every earnings-category name available in the dataset.

    Returns:
        List[str]: Category names sorted alphabetically.
    """
    return list_all_earnings_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate an earnings-category name to its identifier.

    Args:
        category_name (str): The category name (case-insensitive).
    Returns:
        int: The ``category_id``.
    """
    return get_category_id(category_name)


@_make_tool
def get_earnings_amount_tool(company_name: str, year: int, category_name: str) -> float:
    """Return the amount (in millions USD) recognised by *company_name* in the
    specified *category_name* for *year*.

    Args:
        company_name (str): e.g., "PPG Industries".
        year (int): Four-digit fiscal year.
        category_name (str): e.g., "interest income".
    Returns:
        float: Numeric amount (positive for income, negative for loss).
    """
    return get_earnings_amount(company_name, year, category_name)


@_make_tool
def get_total_stock_comp_tool(company_name: str, year: int) -> float:
    """Return the total stock-based compensation cost for *company_name* in *year*.

    Args:
        company_name (str): Company name.
        year (int): Fiscal year.
    Returns:
        float: Stock-based compensation cost (millions USD).
    """
    return get_total_stock_comp(company_name, year)


@_make_tool
def compare_amounts_is_first_greater_tool(first_amount: float, second_amount: float) -> bool:
    """Utility to test whether *first_amount* > *second_amount*.

    Args:
        first_amount (float): First numeric value.
        second_amount (float): Second numeric value.
    Returns:
        bool: ``True`` if *first_amount* is strictly greater.
    """
    return compare_amounts_is_first_greater(first_amount, second_amount)


@_make_tool
def get_raw_stock_comp_records_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """Return the per-cost-centre breakdown of stock-based compensation.

    Args:
        company_name (str): The company to query.
        year (int): Fiscal year.
    Returns:
        List[Tuple[str, float]]: Tuples of ``(cost_center_name, cost)``.
    """
    return get_raw_stock_comp_records(company_name, year)


# Consolidate the wrapped tools in a list – order does not matter
TOOLS = [
    list_company_names_tool,
    get_company_id_tool,
    list_all_earnings_categories_tool,
    get_category_id_tool,
    get_earnings_amount_tool,
    get_total_stock_comp_tool,
    compare_amounts_is_first_greater_tool,
    get_raw_stock_comp_records_tool,
]

###############################################################################
#                    Agent factory & CLI interface                            #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our toolset and LLM back-end."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,  # generous limit
        verbosity_level=1,  # concise logging; full trace will be stored separately
        return_full_result=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning/tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise detailed trace to JSON
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()