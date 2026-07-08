import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific low-level helper functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_report_details_by_year,
    list_expense_category_names,
    get_category_id_by_name,
    get_line_item_amount,
    list_all_line_items_for_year,            #  decoy
    get_average_expense_for_category_across_years,  #  decoy
)

###############################################################################
# 1.  Wrap helper functions with smolagents @tool decorator                   #
###############################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year that has a financial report recorded.

    Returns:
        List[int]: A sorted list of fiscal years present in the database.
    """
    return list_available_fiscal_years()


@_make_tool
def get_report_details_by_year_tool(year: int) -> Dict[str, str]:
    """Fetch metadata (e.g. internal report_id) for a given fiscal year.

    Args:
        year (int): The fiscal year whose report metadata you need, e.g. 2009.

    Returns:
        Dict[str, str]: A dictionary like ``{"report_id": int, "created_ts": str}``.
    """
    return get_report_details_by_year(year)


@_make_tool
def list_expense_category_names_tool() -> List[str]:
    """List all expense category names that appear in the database.

    Returns:
        List[str]: Category names such as ``["Pretax Pension Expense", ...]``.
    """
    return list_expense_category_names()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a human-readable category name into its internal identifier.

    Args:
        category_name (str): Exact category name, e.g. "Pretax Pension Expense".

    Returns:
        int: The corresponding ``category_id`` primary key.
    """
    return get_category_id_by_name(category_name)


@_make_tool
def get_line_item_amount_tool(report_id: int, category_id: int) -> int:
    """Return the amount (in millions) for a (report, category) pair.

    Args:
        report_id (int): The internal report identifier (foreign key).
        category_id (int): The internal category identifier (foreign key).

    Returns:
        int: Amount in *millions* of USD stored in the line-item.
    """
    return get_line_item_amount(report_id, category_id)

###############################################################################
# 2.  Optional / "decoy" tools – not needed for the optimal reasoning path   #
###############################################################################


@_make_tool
def list_all_line_items_for_year_tool(year: int) -> List[Tuple[str, int]]:
    """Return every (category, amount) pair for the specified year.

    Args:
        year (int): Fiscal year of interest.

    Returns:
        List[Tuple[str, int]]: A list like ``[("Health Care Costs", 75), ...]``.
    """
    return list_all_line_items_for_year(year)


@_make_tool
def get_average_expense_for_category_across_years_tool(category_name: str) -> float:
    """Compute the mean expense of a category across all years (decoy tool).

    Args:
        category_name (str): The category whose average you want to compute.

    Returns:
        float: Arithmetic mean (millions USD) across all available years.
    """
    return get_average_expense_for_category_across_years(category_name)


###############################################################################
# 3.  Helper to assemble the ToolCallingAgent                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str, optional): OpenAI chat-model identifier. Defaults to
            ``gpt-3.5-turbo-0613``.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Custom OpenAI API base URL.

    Returns:
        ToolCallingAgent: A fully-configured agent ready for inference.
    """

    tool_registry = [
        list_available_fiscal_years_tool,
        get_report_details_by_year_tool,
        list_expense_category_names_tool,
        get_category_id_by_name_tool,
        get_line_item_amount_tool,
        list_all_line_items_for_year_tool,              # decoy
        get_average_expense_for_category_across_years_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 4.  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    answer_str = str(result.output).strip()
    Path(args.output).write_text(answer_str)

    # Store a lightweight verbose trace that is always JSON-serialisable
    verbose_payload = {
        "answer": answer_str,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
