import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool  # decorator that turns a function into a smolagents Tool
except ImportError as exc:  # pragma: no cover – smolagents is guaranteed in the eval environment
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_company_id as _get_company_id,
    list_snapshot_dates as _list_snapshot_dates,
    get_total_employees as _get_total_employees,
    list_unions as _list_unions,
    get_union_id as _get_union_id,
    get_union_employee_count as _get_union_employee_count,
    list_departments as _list_departments,
    get_department_employee_count as _get_department_employee_count,
)

# ---------------------------------------------------------------------------
# Wrapper helpers → smolagents Tools
# ---------------------------------------------------------------------------


@_tool
def list_companies_tool() -> List[str]:
    """Return the names of *all* companies stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of company names.
    """

    return _list_companies()


@_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: N802 (smolagents requires *_tool suffix)
    """Translate a company name to its internal numeric identifier.

    Args:
        company_name (str): Human-readable company name (case-insensitive).

    Returns:
        int: Internal *company_id* used by the database.
    """

    return _get_company_id(company_name)


@_tool
def list_snapshot_dates_tool(company_id: int) -> List[str]:
    """List all dates for which an overall head-count snapshot exists.

    Args:
        company_id (int): Numeric company identifier obtained from ``get_company_id_tool``.

    Returns:
        List[str]: ISO-8601 dates (YYYY-MM-DD) sorted in ascending order.
    """

    return _list_snapshot_dates(company_id)


@_tool
def get_total_employees_tool(company_id: int, snapshot_date: str) -> int:
    """Return total employees for a company on a given date.

    Args:
        company_id (int): Internal company identifier.
        snapshot_date (str): Date of interest in ISO format (YYYY-MM-DD).

    Returns:
        int: Employee head-count for the company on that date.
    """

    return _get_total_employees(company_id, snapshot_date)


@_tool
def list_unions_tool(company_id: int) -> List[str]:
    """Return the names of unions that have any relationship with the company.

    Args:
        company_id (int): Internal company identifier.

    Returns:
        List[str]: Alphabetically sorted union names.
    """

    return _list_unions(company_id)


@_tool
def get_union_id_tool(union_name: str) -> int:
    """Translate a labour-union name to its internal numeric identifier.

    Args:
        union_name (str): Human-readable union name (case-insensitive).

    Returns:
        int: Internal *union_id* used by the database.
    """

    return _get_union_id(union_name)


@_tool
def get_union_employee_count_tool(company_id: int, union_id: int, snapshot_date: str) -> int:
    """Return the number of employees represented by a union on a specific date.

    Args:
        company_id (int): Internal company identifier.
        union_id (int): Internal union identifier.
        snapshot_date (str): Date in ISO format (YYYY-MM-DD).

    Returns:
        int: Head-count represented by the union at the company on the date.
    """

    return _get_union_employee_count(company_id, union_id, snapshot_date)


# ---------------------------  Distraction tools  ---------------------------


@_tool
def list_departments_tool(company_id: int) -> List[str]:
    """Return the department names for the given company (auxiliary information).

    Args:
        company_id (int): Internal company identifier.

    Returns:
        List[str]: Department names (may be empty).
    """

    return _list_departments(company_id)


@_tool
def get_department_employee_count_tool(company_id: int, dept_name: str, snapshot_date: str) -> Optional[int]:
    """Return the employee count for a department on a specific date.

    *This tool is not necessary for the optimal solution; it exists to add
    potential detours in the agent's reasoning space.*

    Args:
        company_id (int): Internal company identifier.
        dept_name (str): Department name as obtained from ``list_departments_tool``.
        snapshot_date (str): Date in ISO format (YYYY-MM-DD).

    Returns:
        Optional[int]: Head-count for the department, or ``None`` if no data exists.
    """

    return _get_department_employee_count(company_id, dept_name, snapshot_date)


# ---------------------------------------------------------------------------
# Agent builder
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to all available tools.

    Args:
        model_name (str): OpenAI chat model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): OpenAI API key (or ``None`` if provided via env var).
        api_base (Optional[str]): Base URL for the OpenAI API (rarely needed).

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """

    tool_registry = [
        list_companies_tool,
        get_company_id_tool,
        list_snapshot_dates_tool,
        get_total_employees_tool,
        list_unions_tool,
        get_union_id_tool,
        get_union_employee_count_tool,
        list_departments_tool,              # noise
        get_department_employee_count_tool, # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the QA agent with tool-calling capabilities.")

    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which to write the agent's *final* answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's reasoning / tool-call transcript",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (overrides env var if provided)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (rarely needed)")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": str(result.messages)})
    )


if __name__ == "__main__":
    main()