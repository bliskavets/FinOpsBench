import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency (available in the eval environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – smolagents provided by infra
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_departments,
    get_department_headcount,
    sum_headcounts,
    calculate_percentage_growth,
    get_operating_expenses,   # distractor
    compare_expense_growth,   # distractor
)

###############################################################################
# 1️⃣  Wrap low-level helpers with @tool ‑- proper docstrings are **required** #
###############################################################################


@tool
def list_departments_tool(active_only: bool = True) -> List[str]:
    """Return company department names.

    Args:
        active_only: When *True* (default) only departments flagged as active
            in the database are returned. When *False* every department is
            included, even if it has been closed.

    Returns:
        A list with the department names (strings).
    """
    return list_departments(active_only=active_only)


@tool
def get_department_headcount_tool(department_name: str, year: int) -> int:
    """Retrieve the employee head-count for a single department and year.

    Args:
        department_name: The exact department name (case-sensitive).
        year: Fiscal year for which the head-count is requested.

    Returns:
        Number of employees (integer). Returns *0* if the department had no
        employees recorded for that year.
    """
    return get_department_headcount(department_name, year)


@tool
def sum_headcounts_tool(department_names: List[str], year: int) -> int:
    """Sum the head-counts for several departments in a given year.

    Args:
        department_names: List of department names to include in the total.
        year: Fiscal year of interest.

    Returns:
        Total number of employees across the supplied departments for *year*.
    """
    return sum_headcounts(department_names, year)


@tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage growth between two numeric values.

    Args:
        old_value: The reference (base) value.
        new_value: The value in the next period.

    Returns:
        Growth expressed as a *percentage* (e.g. 2.3 meaning 2.3%).
    """
    return calculate_percentage_growth(old_value, new_value)

# ------------------------------  Distractors  ------------------------------ #


@tool
def get_operating_expenses_tool(year: int) -> float:
    """Fetch operating expenses for *year* (not needed for the task).

    Args:
        year: Fiscal period.

    Returns:
        Operating expenses expressed in arbitrary units (float).
    """
    return get_operating_expenses(year)


@tool
def compare_expense_growth_tool(year1: int, year2: int) -> float:
    """Percentage change in operating expenses between two years.

    Args:
        year1: Base year.
        year2: Comparison year.

    Returns:
        Percentage growth figure (float).
    """
    return compare_expense_growth(year1, year2)

###############################################################################
# 2️⃣  Helper to build the agent instance                                     #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired with all available tools."""

    tool_objects = [
        list_departments_tool,
        get_department_headcount_tool,
        sum_headcounts_tool,
        calculate_percentage_growth_tool,
        get_operating_expenses_tool,   # distractor
        compare_expense_growth_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=2,     # compact logs; change to higher for debugging
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")

    args = parser.parse_args()

    # 1⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2⃣  Build & run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3⃣  Persist artefacts expected by the evaluation harness
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "raw_result_repr": repr(result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
