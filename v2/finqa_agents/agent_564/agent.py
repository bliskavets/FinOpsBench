import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the eval infra provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"  # noqa: E501
        "`pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    search_category,
    get_accrual_amount,
    calculate_percentage_change,
    get_adjustment_sum,
)

###############################################################################
#                           Tool-wrapper helpers                              #
###############################################################################


@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return the list of fiscal years available in the dataset.

    Returns:
        List[int]: Every fiscal year contained in the synthetic database.
    """
    return list_fiscal_years()


@_tool
def search_category_tool(keyword: str) -> List[str]:
    """Find category codes whose *code* or *label* contains *keyword*.

    Args:
        keyword: Case-insensitive substring to look for (e.g. "interest").

    Returns:
        List[str]: Category codes that match the keyword search.
    """
    return search_category(keyword)


@_tool
def get_accrual_amount_tool(year: int, category_code: str) -> float:
    """Retrieve the accrual *amount* for a (year, category) pair.

    Args:
        year: Fiscal year (e.g. 2016).
        category_code: Canonical category code (e.g. "interest_and_penalties").

    Returns:
        float: Accrual amount, in millions of USD.
    """
    return get_accrual_amount(year, category_code)


@_tool
def calculate_percentage_change_tool(
    new_value: float, old_value: float, decimals: int = 2
) -> float:
    """Compute the truncated percentage change between two numbers.

    Args:
        new_value: The more recent value (numerator of the change).
        old_value: The prior period value (denominator of the change).
        decimals: Decimal places to keep; defaults to **2**.

    Returns:
        float: Percentage change, truncated *toward zero* to ``decimals`` places.
    """
    return calculate_percentage_change(new_value, old_value, decimals)


@_tool
def get_adjustment_sum_tool(year: int, category_code: str) -> float:
    """Sum of adjustment journal-entries for the specified (year, category).

    This is a *distractor* tool – it is **not needed** to answer the current
    question, but it exists to make the environment richer.

    Args:
        year: Fiscal year of interest.
        category_code: Category whose adjustments should be aggregated.

    Returns:
        float: Net adjustment amount recorded for that year & category.
    """
    return get_adjustment_sum(year, category_code)


###############################################################################
#                               Build agent                                  #
###############################################################################

def build_agent(
    model_name: str, api_key: Optional[str], api_base: Optional[str]
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objs: List[Tool] = [
        list_fiscal_years_tool,
        search_category_tool,
        get_accrual_amount_tool,
        calculate_percentage_change_tool,
        get_adjustment_sum_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,  # allow several reasoning / tool iterations
        return_full_result=True,
    )
    return agent


###############################################################################
#                                  CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(
        description="Run the QA agent on the synthetic finance environment."
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to system prompt text file"
    )
    parser.add_argument("--output", required=True, help="File for the agent's answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="Underlying chat model"
    )
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Normalise return structure across smolagents versions
    if isinstance(result, str):
        final_answer: str = result.strip()
        verbose_blob: Dict[str, Any] = {"output": final_answer}
    else:
        final_answer = str(result.output).strip()
        verbose_blob = {
            "output": final_answer,
            "messages": [str(m) for m in getattr(result, "messages", [])],
        }

    # 4️⃣  Persist
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps(verbose_blob, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
