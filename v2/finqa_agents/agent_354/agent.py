import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel  # type: ignore
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

"""
Agent script for answering the American Tower Corporation 401(k)-match
question using *smolagents* tool calling.

This file fixes the runtime error that was previously raised by adding
complete Google-style docstrings for every wrapped function so that
`smolagents` can generate a JSON schema for the tool signatures.
"""

# ---------------------------------------------------------------------------
# Domain-specific Python functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_plan_id_by_name,
    list_contribution_years_for_plan,
    get_contribution_amount_cents,
    convert_cents_to_dollars,
    calculate_average,
    # Distraction tools (not needed to obtain the correct answer but exposed)
    get_employee_salary_cents,
    read_financial_note,
)

# ---------------------------------------------------------------------------
# Wrap each function with the smolagents `@tool` decorator.  Each docstring
# now contains explicit parameter and return-value sections so that
# smolagents can auto-generate the JSON schema without error.
# ---------------------------------------------------------------------------

@_make_tool
def find_plan_id_by_name_tool(plan_name: str) -> int:
    """Return the numeric ID of a retirement plan.

    Args:
        plan_name (str): The exact (case-insensitive) name of the plan to look up.

    Returns:
        int: The unique identifier of the plan.
    """
    return int(find_plan_id_by_name(plan_name))


@_make_tool
def list_contribution_years_for_plan_tool(
    plan_id: int, contribution_type: str = "company_match"
) -> List[int]:
    """List years that have a recorded contribution for the plan.

    Args:
        plan_id (int): Numeric identifier of the retirement plan.
        contribution_type (str, optional): Type of contribution to filter on,
            e.g. ``"company_match"``.  Defaults to ``"company_match"``.

    Returns:
        List[int]: A sorted list of distinct fiscal years.
    """
    return list_contribution_years_for_plan(plan_id, contribution_type)


@_make_tool
def get_contribution_amount_cents_tool(
    plan_id: int, year: int, contribution_type: str = "company_match"
) -> int:
    """Fetch the contribution amount for a specific year.

    Args:
        plan_id (int): Numeric identifier of the retirement plan.
        year (int): Fiscal year to query.
        contribution_type (str, optional): Contribution category, defaults to
            ``"company_match"``.

    Returns:
        int: Amount expressed in *cents*.
    """
    return int(get_contribution_amount_cents(plan_id, year, contribution_type))


@_make_tool
def convert_cents_to_dollars_tool(amount_cents: int) -> float:
    """Convert a value in cents to dollars.

    Args:
        amount_cents (int): Monetary amount expressed in cents.

    Returns:
        float: Same monetary amount expressed in dollars.
    """
    return convert_cents_to_dollars(amount_cents)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    Args:
        numbers (List[float]): List containing the numeric values to average.

    Returns:
        float: The arithmetic mean of the supplied values.
    """
    return calculate_average(numbers)

# -------------------------------  Distractors  ------------------------------

@_make_tool
def get_employee_salary_cents_tool(employee_id: int, year: int) -> int:
    """Return an employee’s salary (in cents).

    Args:
        employee_id (int): Unique identifier of the employee.
        year (int): Fiscal year whose salary is requested.

    Returns:
        int: Salary expressed in cents.
    """
    return int(get_employee_salary_cents(employee_id, year))


@_make_tool
def read_financial_note_tool(year: int) -> str:
    """Retrieve the narrative disclosure note for a specific year.

    Args:
        year (int): Fiscal year of the note to retrieve.

    Returns:
        str: Narrative text of the requested financial note.
    """
    return read_financial_note(year)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a smolagents ``ToolCallingAgent`` configured with our tools.

    Args:
        model_name (str, optional): OpenAI chat-model identifier. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str], optional): OpenAI API key. Defaults to ``None``;
            the library will fall back to environment variables.
        api_base (Optional[str], optional): Alternate base URL for the OpenAI
            API.  Useful for Azure or self-hosted proxies.  Defaults to ``None``.

    Returns:
        ToolCallingAgent: Configured agent ready for ``.run(system_prompt)``.
    """

    tool_objects: List[Tool] = [
        find_plan_id_by_name_tool,
        list_contribution_years_for_plan_tool,
        get_contribution_amount_cents_tool,
        convert_cents_to_dollars_tool,
        calculate_average_tool,
        # Distraction tools
        get_employee_salary_cents_tool,
        read_financial_note_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,  # include reasoning in the verbose trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the 401(k)-match QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path where the agent’s reasoning & tool-call trace will be stored (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
