"""agent.py
Corrected agent runner for the *inventory-percentage* task
=========================================================
This revision fixes the docstrings of every tool wrapper so that they follow
*Google-style* ("Args:" / "Returns:") formatting which `smolagents` is able to
parse into a JSON schema.  All unrelated / duplicated content from the previous
file has been removed so that the agent focuses solely on the inventory task.

CLI example
-----------
python agent.py \
    --system_prompt_file agent_system_prompt.txt \
    --output agent_answer.txt \
    --output_verbose agent_verbose.json \
    --model_name gpt-3.5-turbo-0613 \
    --api_key $OPENAI_API_KEY

The script writes two files:
* *output* – the final answer produced by the LLM (e.g. "49%")
* *output_verbose* – JSON payload with the full reasoning / message trace
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – fail clearly if missing
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_inventory_categories,
    get_category_breakdown,
    sum_amounts,
    get_total_inventory,
    calculate_percentage,
    format_percentage,
    get_obsolete_inventory_amount,   # distractor
    get_random_years_with_data,      # distractor
)

###############################################################################
# Tool wrappers – *every* docstring now has explicit Args / Returns sections.
###############################################################################

@_tool
def list_inventory_categories_tool() -> List[str]:
    """List all inventory category *codes*.

    Returns:
        List[str]: Sorted list of category codes, e.g.::

            ["finished_goods", "raw_materials_and_packaging", ...]
    """

    return list_inventory_categories()


@_tool
def get_category_breakdown_tool(year: int, category_code: str) -> List[Tuple[str, float]]:  # noqa: D401
    """Return the sub-components of an inventory category.

    Args:
        year (int): Fiscal year (e.g. ``2007``).
        category_code (str): Inventory category code, such as
            ``"raw_materials_and_packaging"``.

    Returns:
        List[Tuple[str, float]]: A list of ``(sub_category, amount)`` tuples
        where *amount* is expressed in **millions of USD**.
    """

    return get_category_breakdown(year, category_code)


@_tool
def sum_amounts_tool(values: List[float]) -> float:
    """Add together a list of numbers.

    Args:
        values (List[float]): Numbers to be added.

    Returns:
        float: Arithmetic sum of *values*.
    """

    return sum_amounts(values)


@_tool
def get_total_inventory_tool(year: int) -> float:
    """Fetch the *total* inventories amount for a fiscal year.

    Args:
        year (int): Fiscal year (e.g. 2007).

    Returns:
        float: Total inventories (millions of USD).
    """

    return get_total_inventory(year)


@_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> float:
    """Compute a percentage value.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator (must be non-zero).

    Returns:
        float: ``numerator / denominator * 100``.
    """

    return calculate_percentage(numerator, denominator)


@_tool
def format_percentage_tool(value: float, rounding: str = "nearest_int") -> str:  # noqa: D401
    """Format a raw percentage into a human-readable string.

    Args:
        value (float): Raw percentage value (e.g. ``49.17``).
        rounding (str, optional): Rounding strategy – ``"nearest_int"`` (default)
            or ``"one_decimal"``.

    Returns:
        str: Formatted percentage, e.g. ``"49%"`` or ``"49.2%"``.
    """

    return format_percentage(value, rounding=rounding)

# --------------------------- DISTRACTOR tools ------------------------------

@_tool
def get_obsolete_inventory_amount_tool(year: int) -> float:
    """Retrieve the *obsolete inventory* figure (distractor).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Obsolete inventory amount (millions of USD).
    """

    return get_obsolete_inventory_amount(year)


@_tool
def get_random_years_with_data_tool(limit: int = 3) -> List[int]:
    """Return random fiscal years present in the dataset (distractor).

    Args:
        limit (int, optional): Maximum number of years to return. Default is 3.

    Returns:
        List[int]: Randomly selected fiscal years.
    """

    return get_random_years_with_data(limit)

###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* for the task.

    Args:
        model_name (str, optional): OpenAI chat-model name. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key. If *None*, the environment
            variable is used.
        api_base (str, optional): Custom base URL for self-hosted or Azure-style
            endpoints.

    Returns:
        ToolCallingAgent: Configured agent instance.
    """

    tool_objects: List[Tool] = [
        list_inventory_categories_tool,
        get_category_breakdown_tool,
        sum_amounts_tool,
        get_total_inventory_tool,
        calculate_percentage_tool,
        format_percentage_tool,
        # Distractors
        get_obsolete_inventory_amount_tool,
        get_random_years_with_data_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,         # ample for a 4–6 step solution
        verbosity_level=20,   # ensures a rich trace for debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the inventory-analysis agent (smolagents).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the OpenAI API (optional)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose reasoning trace
    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)  # compatibility between pydantic v1/v2
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")

    # Echo for humans
    print(final_answer)


if __name__ == "__main__":
    main()
