import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # decorator helper
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the eval harness installs deps
    raise ImportError(
        "The 'smolagents' python package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions from *our* augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_report_ids,
    get_item_names_by_category,
    sum_items,
    get_debt_value,
    compute_total,
    compute_percentage,
    # Distractors (exposed on purpose – not needed for the optimal path)
    list_macro_scenarios,
    get_fx_rate,
)

###############################################################################
# Helpers: wrap each python function into a smolagents.Tool with rich docstrings
###############################################################################

@_make_tool
def list_report_ids_tool(year: int, period: Optional[str] = None) -> List[int]:
    """Return identifiers of regulatory reports for a given fiscal year.

    Args:
        year (int): Four-digit fiscal year (e.g., 2017).
        period (Optional[str], optional): Period label such as ``"FY"`` or
            ``"12-31"``.  If *None*, all periods for the year are returned.

    Returns:
        List[int]: A list of ``report_id`` values that match the criteria.
    """

    return list_report_ids(year, period)


@_make_tool
def get_item_names_by_category_tool(category: str = "Liquid Asset") -> List[str]:
    """Retrieve balance-sheet item names that belong to a category.

    Args:
        category (str): High-level category such as ``"Liquid Asset"`` or
            ``"Non-Liquid Asset"``.  Defaults to ``"Liquid Asset"``.

    Returns:
        List[str]: Item names that fall under the requested category.
    """

    return get_item_names_by_category(category)


@_make_tool
def sum_items_tool(report_id: int, item_names: List[str]) -> float:
    """Sum the values of several items inside a single report.

    Args:
        report_id (int): Identifier of the financial report.
        item_names (List[str]): List of balance-sheet line-item names to sum.

    Returns:
        float: Combined value of the requested items, in billions USD.
    """

    return sum_items(report_id, item_names)


@_make_tool
def get_debt_value_tool(report_id: int, debt_type: str) -> float:
    """Fetch the value of a specific debt type from a report.

    Args:
        report_id (int): Report identifier obtained via ``list_report_ids``.
        debt_type (str): Debt classification, e.g., ``"Senior"`` or
            ``"Subordinated"``.

    Returns:
        float: Debt amount in billions USD for the chosen type.
    """

    return get_debt_value(report_id, debt_type)


@_make_tool
def compute_total_tool(values: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        values (List[float]): List of numbers to add.

    Returns:
        float: Sum of *values*.
    """

    return compute_total(values)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 0) -> str:
    """Compute ``numerator / denominator × 100`` as a percentage string.

    Args:
        numerator (float): Dividend (same units as *denominator*).
        denominator (float): Divisor – must be non-zero.
        precision (int, optional): Number of decimal places.  ``0`` (default)
            rounds to the nearest whole percent.

    Returns:
        str: Percentage formatted with a trailing ``"%"`` symbol.
    """

    return compute_percentage(numerator, denominator, precision)

# ---------------------------------------------------------------------------
#  🪤  Distractor tools (never required for the optimal solution)  🪤
# ---------------------------------------------------------------------------

@_make_tool
def list_macro_scenarios_tool() -> List[tuple]:
    """List pre-loaded macro-economic stress scenarios (distractor).

    Returns:
        List[tuple]: Tuples of ``(scenario_id, name)``.
    """

    return list_macro_scenarios()


@_make_tool
def get_fx_rate_tool(ccy: str, as_of_date: str) -> float:
    """Retrieve an FX rate (distractor).

    Args:
        ccy (str): ISO currency code (e.g., ``"EUR"``).
        as_of_date (str): ISO date (YYYY-MM-DD).

    Returns:
        float: FX rate to USD.
    """

    return get_fx_rate(ccy, as_of_date)

###############################################################################
# Build the ToolCallingAgent wired with our tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` configured with tools.

    Args:
        model_name (str): OpenAI chat-model name.  Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Custom OpenAI endpoint base URL.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    tool_objects: List[Tool] = [
        list_report_ids_tool,
        get_item_names_by_category_tool,
        sum_items_tool,
        get_debt_value_tool,
        compute_total_tool,
        compute_percentage_tool,
        # Distractors
        list_macro_scenarios_tool,
        get_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point – execute the agent and persist outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(
        description="Run the tool-enabled LLM agent on a financial QA prompt."
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file capturing the agent's reasoning & messages"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # For debugging: save full message history
    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()