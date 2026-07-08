#!/usr/bin/env python
"""agent.py
============
Smolagents runner wired to the tool-set in ``tools_augmented.py``.  The sole
purpose is to let an LLM figure out—via tool calls—the answer to the question:

    "In 2008 what was the percentage change in the unrecognized tax benefits?"

The script wraps each public function from *tools_augmented.py* with the
``@tool`` decorator so that the agent can invoke them.  **Every wrapper has a
complete docstring with parameter descriptions** because smolagents uses the
Google-style "Args:" section to auto-generate a JSON schema.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation env will install it
    raise ImportError(
        "The 'smolagents' package must be installed in the execution environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – after smolagents import
    list_available_fiscal_years,
    get_opening_unrecognized_tax_benefit_balance,
    list_unrecognized_tax_benefit_events,
    get_total_unrecognized_tax_benefit_change,
    compute_ending_unrecognized_tax_benefit_balance,
    sum_numbers,
    calculate_percentage_change,
    get_pension_expense,          # distractor
    get_interest_and_penalties,   # distractor
)

###############################################################################
# Tool wrappers – **docstrings must list every parameter for smolagents**
###############################################################################

@_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the database.

    Returns:
        List[int]: A sorted list of fiscal years (e.g. ``[2006, 2007, 2008]``).
    """
    return list_available_fiscal_years()


@_tool
def get_opening_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Opening balance of unrecognized tax benefits.

    Args:
        fiscal_year (int): The fiscal year of interest (e.g. ``2008``).

    Returns:
        int: Opening balance expressed in *thousands* of USD.
    """
    return get_opening_unrecognized_tax_benefit_balance(fiscal_year)


@_tool
def list_unrecognized_tax_benefit_events_tool(
    fiscal_year: int,
    include_zero_impact: bool = False,
) -> List[Tuple[str, int]]:
    """List individual change events for a fiscal year.

    Args:
        fiscal_year (int): Fiscal year to inspect (e.g. ``2008``).
        include_zero_impact (bool, optional): If ``True`` include events whose
            ``change_k$`` is zero.  Defaults to ``False``.

    Returns:
        List[Tuple[str, int]]: A list of ``(event_type, change_k$)`` tuples.
    """
    return list_unrecognized_tax_benefit_events(
        fiscal_year, include_zero_impact=include_zero_impact
    )


@_tool
def get_total_unrecognized_tax_benefit_change_tool(fiscal_year: int) -> int:
    """Net change (Σ change_k$) for the fiscal year.

    Args:
        fiscal_year (int): Fiscal year (e.g. ``2008``).

    Returns:
        int: The net change in *thousands* of USD (may be negative).
    """
    return get_total_unrecognized_tax_benefit_change(fiscal_year)


@_tool
def compute_ending_unrecognized_tax_benefit_balance_tool(fiscal_year: int) -> int:
    """Ending balance = opening balance + net change.

    Args:
        fiscal_year (int): Fiscal year (e.g. ``2008``).

    Returns:
        int: Ending balance in *thousands* of USD.
    """
    return compute_ending_unrecognized_tax_benefit_balance(fiscal_year)


@_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of a list of integers.

    Args:
        numbers (List[int]): A list of integers to add together.

    Returns:
        int: The summed value.
    """
    return sum_numbers(numbers)


@_tool
def calculate_percentage_change_tool(
    start_amount: int, end_amount: int, decimals: int = 1
) -> float:
    """Compute percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount (int): The starting value (denominator).
        end_amount (int):   The ending value (numerator – start).
        decimals (int, optional): Number of decimal places to round to.
            Defaults to ``1``.

    Returns:
        float: The percentage change rounded to the requested decimals.
    """
    return calculate_percentage_change(start_amount, end_amount, decimals)


# ------------------------- Distractor tools -------------------------------

@_tool
def get_pension_expense_tool(fiscal_year: int) -> int:
    """Pension expense for the fiscal year.

    Args:
        fiscal_year (int): Fiscal year (irrelevant to the main task).

    Returns:
        int: Pension expense in thousands of USD.
    """
    return get_pension_expense(fiscal_year)


@_tool
def get_interest_and_penalties_tool(fiscal_year: int) -> Tuple[int, int]:
    """Interest & penalties recognised for the fiscal year.

    Args:
        fiscal_year (int): Fiscal year (e.g. ``2008``).

    Returns:
        Tuple[int, int]: ``(interest_k$, penalties_k$)`` – both in thousands.
    """
    return get_interest_and_penalties(fiscal_year)


###############################################################################
# Helper to construct the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name (str): OpenAI chat-model name (e.g. ``gpt-3.5-turbo-0613``).
        api_key (str, optional): OpenAI API key.  Defaults to ``None``.
        api_base (str, optional): Alternate API base URL. Defaults to ``None``.

    Returns:
        ToolCallingAgent: A configured agent ready to run.
    """
    tool_objects = [
        list_available_fiscal_years_tool,
        get_opening_unrecognized_tax_benefit_balance_tool,
        list_unrecognized_tax_benefit_events_tool,
        get_total_unrecognized_tax_benefit_change_tool,
        compute_ending_unrecognized_tax_benefit_balance_tool,
        sum_numbers_tool,
        calculate_percentage_change_tool,
        get_pension_expense_tool,          # distractor
        get_interest_and_penalties_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean; full trace stored separately
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  System prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # The "messages" field contains objects; convert to dicts if possible.
    verbose_messages = []
    for m in result.messages:
        if hasattr(m, "to_dict"):
            verbose_messages.append(m.to_dict())
        else:
            # Fallback to str representation (shouldn't normally happen)
            verbose_messages.append(str(m))

    verbose_payload = {
        "final_answer": final_answer,
        "messages": verbose_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
