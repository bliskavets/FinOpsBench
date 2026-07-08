import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Any

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_cash_flow_statement_id,
    list_financing_line_items,
    get_financing_line_item_amount,
    calculate_percentage_change,
    list_years_with_statements,
    get_random_financial_ratio,
    calculate_absolute_value,
)

###############################################################################
# Wrap every helper in a `@tool` so that the LLM can invoke it by name.       #
###############################################################################


@_make_tool
def get_cash_flow_statement_id_tool(year: int) -> int:
    """Return the internal identifier of the cash-flow statement for *year*.

    Args:
        year (int): Fiscal year (e.g. ``2007``).

    Returns:
        int: Primary-key identifier of the corresponding cash-flow statement.
    """
    return get_cash_flow_statement_id(year)


@_make_tool
def list_financing_line_items_tool(statement_id: int) -> List[Tuple[str, float]]:
    """List **all** financing line-items in a cash-flow statement.

    Args:
        statement_id (int): Identifier obtained from
            ``get_cash_flow_statement_id_tool``.

    Returns:
        List[Tuple[str, float]]: Each tuple is ``(line_item_name, amount_millions)``.
    """
    return list_financing_line_items(statement_id)


@_make_tool
def get_financing_line_item_amount_tool(statement_id: int, line_item_name: str) -> float:
    """Return the numeric amount for a specific financing line-item.

    Args:
        statement_id (int): Cash-flow statement identifier.
        line_item_name (str): Exact name of the desired financing line-item.

    Returns:
        float: Amount in **millions** of USD (signed).
    """
    return get_financing_line_item_amount(statement_id, line_item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    The formula used is ``(new_value − old_value) / old_value × 100``.

    Args:
        old_value (float): Baseline numeric value.
        new_value (float): New numeric value.

    Returns:
        float: Percentage change (sign preserved).
    """
    return calculate_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for the optimal reasoning)
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_statements_tool() -> List[int]:
    """Return every fiscal year for which a cash-flow statement exists.

    Returns:
        List[int]: Sorted list of fiscal years.
    """
    return list_years_with_statements()


@_make_tool
def get_random_financial_ratio_tool(year: int) -> float:
    """Return a randomly-generated (irrelevant) financial ratio.

    Args:
        year (int): Fiscal year – input is only used to seed the RNG so that
            results are deterministic.

    Returns:
        float: A pseudo-random ratio between 0.05 and 0.45.
    """
    return get_random_financial_ratio(year)


@_make_tool
def calculate_absolute_value_tool(number: float) -> float:
    """Return the absolute value of *number*.

    Args:
        number (float): Any real number.

    Returns:
        float: ``abs(number)``.
    """
    return calculate_absolute_value(number)


###############################################################################
# Helper to construct the ToolCallingAgent wired up with our tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` instance."""

    tool_objs = [
        get_cash_flow_statement_id_tool,
        list_financing_line_items_tool,
        get_financing_line_item_amount_tool,
        calculate_percentage_change_tool,
        list_years_with_statements_tool,
        get_random_financial_ratio_tool,
        calculate_absolute_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning trace in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – reads system prompt, runs agent, saves outputs
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument("--output", required=True, help="File where the agent's answer goes")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning / tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env or arg)")
    parser.add_argument("--api_base", default=None, help="OpenAI compatible base URL")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt supplied by the evaluation harness
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result: Any = agent.run(system_prompt)

    # 3️⃣  Persist plain answer and verbose trace
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
