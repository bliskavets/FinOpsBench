import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple, Dict, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific Python helpers backed by the AUGMENTED SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_income_statement_items,
    list_tax_items,
    get_tax_item_components,
    sum_amounts,
    compute_ratio_percentage,
)

# ============================  TOOL WRAPPERS  ==============================
# Each helper is wrapped with the `@tool` decorator so that the LLM model
# can invoke it through the function-calling interface.  **Every argument**
# must appear in the docstring to satisfy smolagents’ schema generator.
# ---------------------------------------------------------------------------


@_make_tool
def list_income_statement_items_tool(year: int, category: Optional[str] = None) -> List[Tuple[str, float]]:  # type: ignore
    """Return income-statement line items for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2013``).
        category (str, optional): Category filter such as ``"nonoperating"``.
            If *None* (default) the function returns items from all categories.

    Returns:
        list[tuple[str, float]]: Each tuple contains the ``item_name`` and its
            value in **millions of USD**.
    """
    return list_income_statement_items(year, category)


@_make_tool
def list_tax_items_tool(year: int) -> List[Tuple[int, str]]:  # type: ignore
    """List all tax items recorded in a specific year.

    Args:
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        list[tuple[int, str]]: Tuples of ``(tax_item_id, description)``.
    """
    return list_tax_items(year)


@_make_tool
def get_tax_item_components_tool(tax_item_id: int, component_type: Optional[str] = None) -> List[Tuple[str, float]]:  # type: ignore
    """Retrieve components belonging to a tax item.

    Args:
        tax_item_id (int): Identifier obtained from :pyfunc:`list_tax_items_tool`.
        component_type (str, optional): Filter by component type (e.g.,
            ``"benefit"``).  If *None* all components are returned.

    Returns:
        list[tuple[str, float]]: Tuples of ``(component_type, amount_millions)``.
    """
    return get_tax_item_components(tax_item_id, component_type)


@_make_tool
def sum_amounts_tool(numbers: List[float]) -> float:  # type: ignore
    """Return the arithmetic sum of a list of numbers.

    Args:
        numbers (list[float]): Sequence of numeric values (e.g., ``[48.0]``).

    Returns:
        float: Sum of all numbers in ``numbers``.
    """
    return sum_amounts(numbers)


@_make_tool
def compute_ratio_percentage_tool(numerator: float, denominator: float) -> str:  # type: ignore
    """Compute a ratio as a percentage string with one-decimal precision.

    Args:
        numerator (float): Value for the numerator.
        denominator (float): Value for the denominator (must not be zero).

    Returns:
        str: Percentage formatted like ``"41.4%"``.
    """
    return compute_ratio_percentage(numerator, denominator)


@_make_tool
def echo_tool(text: str) -> str:  # type: ignore
    """Echo back the provided *text*.

    Args:
        text (str): An arbitrary string.

    Returns:
        str: The exact same string provided in ``text``.  Mostly useful for
            debugging and therefore *not* required for solving the task.
    """
    return text

# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent instance wired to our toolbox
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent with our tools."""

    tools = [
        list_income_statement_items_tool,
        list_tax_items_tool,
        get_tax_item_components_tool,
        sum_amounts_tool,
        compute_ratio_percentage_tool,
        echo_tool,  # minor distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the BlackRock finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [
            msg._asdict() if hasattr(msg, "_asdict") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
