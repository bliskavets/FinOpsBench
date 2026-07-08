import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval environment provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented tool layer (step 6)       
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    get_yearly_total_for_expense_category,
    get_yearly_total_tax_benefit_for_category,
    get_monthly_breakdown,
    calculate_effective_tax_rate,
)

###############################################################################
#                                 Wrappers                                    #
###############################################################################
# Each wrapper is decorated with `@tool` so smolagents can generate the JSON   
# schema OpenAI tool calls require.  The docstrings MUST provide `Args:`/       
# `Returns:` sections for every parameter / return value; otherwise the        
# library raises DocstringParsingException (the error we are fixing now).      
###############################################################################


@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return the names of **all** expense categories tracked in the system.

    Args:
        None

    Returns:
        A list of expense-category names (strings) sorted alphabetically.
    """

    return list_all_expense_categories()


@_make_tool
def get_yearly_total_for_expense_category_tool(year: int, category_name: str) -> int:
    """Return the **total amount** booked to *category_name* for *year*.

    Args:
        year: Fiscal year (e.g., ``2016``).
        category_name: Exact name of the expense category (case-sensitive).

    Returns:
        The sum of the twelve monthly expense amounts for that category and
        fiscal year, expressed in whole US dollars.
    """

    return get_yearly_total_for_expense_category(year, category_name)


@_make_tool
def get_yearly_total_tax_benefit_for_category_tool(year: int, category_name: str) -> int:
    """Return the annual **tax benefit** associated with an expense category.

    Args:
        year: Fiscal year of interest (e.g., ``2016``).
        category_name: Name of the expense category whose tax benefit should
            be retrieved.

    Returns:
        Total tax benefit for the specified category and year, in whole US
        dollars.
    """

    return get_yearly_total_tax_benefit_for_category(year, category_name)


@_make_tool
def get_monthly_breakdown_tool(year: int, category_name: str) -> List[int]:
    """Return the 12-month breakdown of an expense category.

    Args:
        year: Fiscal year (e.g., ``2016``).
        category_name: Name of the expense category.

    Returns:
        A list of 12 integers where each element corresponds to the amount
        booked in that month (month 1 = January, …, month 12 = December).
    """

    return get_monthly_breakdown(year, category_name)


@_make_tool
def calculate_effective_tax_rate_tool(expense: int, tax_benefit: int) -> float:
    """Compute the effective tax rate applied to a given expense.

    Args:
        expense: Expense amount in whole US dollars (denominator).
        tax_benefit: Tax-benefit amount in whole US dollars (numerator).

    Returns:
        The effective tax rate expressed as a percentage, rounded to one
        decimal place (e.g., ``32.1`` corresponds to 32.1 %).
    """

    return calculate_effective_tax_rate(expense, tax_benefit)

###############################################################################
#                              Agent factory                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the OpenAI chat model (e.g., ``gpt-3.5-turbo``).
        api_key: OpenAI API key. If ``None``, the key must be set via the
            ``OPENAI_API_KEY`` environment variable.
        api_base: Optional custom base URL for the OpenAI API.

    Returns:
        A ready-to-use ``ToolCallingAgent`` capable of calling our finance tools.
    """

    tool_objs = [
        list_all_expense_categories_tool,
        get_yearly_total_for_expense_category_tool,
        get_yearly_total_tax_benefit_for_category_tool,
        get_monthly_breakdown_tool,
        calculate_effective_tax_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,       # safeguard against runaway loops
        verbosity_level=20, # include thoughts + tool traces in verbose output
        return_full_result=True,
    )

###############################################################################
#                               CLI wrapper                                   #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    """Run the agent on the provided system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist concise answer and verbose trace
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "final_answer": run_result.output.strip(),
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()