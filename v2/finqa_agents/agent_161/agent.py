import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_statement_id,
    get_statement_total_amount,
    list_categories_in_statement,
    get_category_amount_within_statement,
    calculate_percentage,
    get_operating_metric,
    get_global_category_total,
)

###############################################################################
# 1.  Wrap every low-level helper with a *smolagents* tool.
#     IMPORTANT: every argument *and the return value* **must** be type-hinted.
###############################################################################


@make_tool
def find_statement_id_tool(year: int, statement_type: str) -> Optional[int]:
    """Return the internal *statement_id* for **statement_type** in **year**.

    Args:
        year: Fiscal year (e.g. ``2013``).
        statement_type: Statement label such as ``"reorganization"``.

    Returns:
        The numeric identifier for the statement or ``None`` if not found.
    """
    return find_statement_id(year, statement_type)


@make_tool
def get_statement_total_amount_tool(statement_id: int) -> Optional[float]:
    """Fetch the *total_amount_millions* for a given **statement_id**.

    Args:
        statement_id: Identifier previously obtained via
            :pyfunc:`find_statement_id_tool`.

    Returns:
        Total amount in millions of USD, or ``None`` if missing.
    """
    return get_statement_total_amount(statement_id)


@make_tool
def list_categories_in_statement_tool(statement_id: int) -> List[str]:
    """List every cost category that belongs to the statement.

    Args:
        statement_id: Identifier of the statement.

    Returns:
        List of category names (strings).
    """
    return list_categories_in_statement(statement_id)


@make_tool
def get_category_amount_within_statement_tool(statement_id: int, category_name: str) -> Optional[float]:
    """Return the amount (in millions) for **category_name** inside the statement.

    Args:
        statement_id: Identifier of the statement.
        category_name: Human-readable label such as ``"professional fees"``.

    Returns:
        Amount in millions of USD, or ``None`` if the category is absent.
    """
    return get_category_amount_within_statement(statement_id, category_name)


@make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:
    """Convert two numbers into a percentage string (one decimal place).

    Args:
        part: Numerator.
        whole: Denominator (must be non-zero).

    Returns:
        Percentage formatted like ``"7.5%"``.
    """
    return calculate_percentage(part, whole)

###############################################################################
# Distraction / supplementary tools – *not required* for the optimal solution
###############################################################################


@make_tool
def get_operating_metric_tool(year: int, metric_name: str) -> Optional[float]:
    """Fetch an operating metric (decoy tool).

    Args:
        year: Fiscal year.
        metric_name: Metric label (e.g. ``"available_seat_miles"``).

    Returns:
        Metric value or ``None``.
    """
    return get_operating_metric(year, metric_name)


@make_tool
def get_global_category_total_tool(year: int, category_name: str) -> Optional[float]:
    """Aggregate a category across *all* statement types (decoy tool).

    Args:
        year: Fiscal year.
        category_name: Category label.

    Returns:
        Aggregated amount in millions, or ``None``.
    """
    return get_global_category_total(year, category_name)

###############################################################################
# 2.  Build the ToolCallingAgent
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent."""

    tools = [
        find_statement_id_tool,
        get_statement_total_amount_tool,
        list_categories_in_statement_tool,
        get_category_amount_within_statement_tool,
        calculate_percentage_tool,
        # Decoy helpers ---------------------------------------------------
        get_operating_metric_tool,
        get_global_category_total_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        verbosity_level=20,  # keep detailed trace for debugging
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Write the plain answer -----------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Write the verbose reasoning log for debugging ------------------------
    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
