import argparse
import json
from pathlib import Path
from typing import Optional, Dict, Any, List

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# smol-agents core
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    get_category_code_by_keyword,
    get_expense_change_dollar,
    get_expense_change_percent,
    calculate_prior_year_amount,
    get_yearly_expense_amount,
)

# =========  Wrap helper functions as smol-agents tools  =====================


@_make_tool
def list_expense_categories_tool() -> List[Dict[str, str]]:
    """Return all expense category codes together with their descriptions.

    Returns:
        List[Dict[str, str]]: Each element looks like
            ``{"code": "OFD", "description": "Occupancy …"}``.
    """
    return list_expense_categories()


@_make_tool
def get_category_code_by_keyword_tool(keyword: str) -> Optional[str]:
    """Find the category *code* whose description contains the given **keyword**.

    Args:
        keyword (str): Word or phrase to search for (case-insensitive).

    Returns:
        Optional[str]: Matching category code (e.g. ``"OFD"``) or ``None`` if
        no match is found.
    """
    return get_category_code_by_keyword(keyword)


@_make_tool
def get_expense_change_dollar_tool(category_code: str, fiscal_year: int) -> Dict[str, Any]:
    """Retrieve the *dollar* change for the specified **category** and **year**.

    Args:
        category_code (str): Short code identifying the expense category.
        fiscal_year (int): Current fiscal year whose change (vs. prior year) is requested.

    Returns:
        Dict[str, Any]: ``{"change_id": int, "change_mn": float}`` where
        *change_id* can be supplied to :pyfunc:`get_expense_change_percent_tool`.
    """
    return get_expense_change_dollar(category_code, fiscal_year)


@_make_tool
def get_expense_change_percent_tool(change_id: int) -> float:
    """Get the **percent change** that corresponds to *change_id*.

    Args:
        change_id (int): Identifier obtained from a dollar-change lookup.

    Returns:
        float: Percent change relative to the prior year.
    """
    return get_expense_change_percent(change_id)


@_make_tool
def calculate_prior_year_amount_tool(change_mn: float, change_pct: float) -> float:
    """Compute the *prior-year* amount using a dollar & percent change.

    Args:
        change_mn (float): Dollar change in millions.
        change_pct (float): Percent change versus the prior year.

    Returns:
        float: Prior-year amount in millions.
    """
    return calculate_prior_year_amount(change_mn, change_pct)


@_make_tool
def get_yearly_expense_amount_tool(category_code: str, fiscal_year: int) -> float:
    """Fetch the recorded total amount for **category_code** in **fiscal_year**.

    Args:
        category_code (str): Expense category code (e.g. ``"OFD"``).
        fiscal_year (int): Fiscal year of interest.

    Returns:
        float: Amount in millions of USD.
    """
    return get_yearly_expense_amount(category_code, fiscal_year)


TOOLS = [
    list_expense_categories_tool,
    get_category_code_by_keyword_tool,
    get_expense_change_dollar_tool,
    get_expense_change_percent_tool,
    calculate_prior_year_amount_tool,
    get_yearly_expense_amount_tool,
]

# ========================  Agent builder  ===================================

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools.

    Args:
        model_name (str): OpenAI chat model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternate base URL for OpenAI-compatible API.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ========================  CLI entry-point  =================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MD&A question-answering agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with full reasoning history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip() if hasattr(result, "output") else str(result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
