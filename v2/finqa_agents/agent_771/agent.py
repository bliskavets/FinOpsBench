import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – evaluation infra supplies smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific helper functions that will be wrapped as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    list_assumption_type_descriptions,
    get_assumption_type_id,
    list_years_with_values,
    get_assumption_value,
    get_all_values,
    compute_percentage_change,
    get_average_assumption_value,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every function MUST have type hints (smolagents requirement)
# ---------------------------------------------------------------------------


@_make_tool
def list_company_names_tool() -> List[str]:
    """Return all company names available in the database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_company_names()


@_make_tool
def get_company_id_tool(name: str) -> Optional[int]:
    """Translate a company *name* into its internal numeric identifier.

    Args:
        name: Exact company name as stored in the database (case-sensitive).
    Returns:
        The integer ID if the company exists, else **None**.
    """

    return get_company_id(name)


@_make_tool
def list_assumption_type_descriptions_tool() -> List[str]:
    """List every assumption-type description available in the database.

    Returns:
        A list of assumption-type descriptions (e.g. "expected volatility").
    """

    return list_assumption_type_descriptions()


@_make_tool
def get_assumption_type_id_tool(description: str) -> Optional[int]:
    """Return the numeric identifier for a given assumption *description*.

    Args:
        description: The assumption description string (e.g. "expected volatility").
    Returns:
        The corresponding `assumption_type_id` or **None** if not found.
    """

    return get_assumption_type_id(description)


@_make_tool
def list_years_with_values_tool(company_id: int, assumption_type_id: int) -> List[int]:
    """List fiscal years that have recorded values for a company / assumption.

    Args:
        company_id: Numeric company identifier.
        assumption_type_id: Numeric assumption-type identifier.
    Returns:
        A sorted list of fiscal years with available data.
    """

    return list_years_with_values(company_id, assumption_type_id)


@_make_tool
def get_assumption_value_tool(company_id: int, assumption_type_id: int, year: int) -> Optional[float]:
    """Retrieve the numeric value for a (company, assumption type, year) triple.

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
        year: Fiscal year.
    Returns:
        The numeric value if present, else **None**.
    """

    return get_assumption_value(company_id, assumption_type_id, year)


@_make_tool
def get_all_values_tool(company_id: int, assumption_type_id: int) -> List[Tuple[int, float]]:
    """Return every (year, value) pair for the given company & assumption.

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
    Returns:
        A list of `(year, value)` tuples ordered by ascending year.
    """

    return get_all_values(company_id, assumption_type_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percent change from *old_value* to *new_value*.

    Args:
        old_value: Base-year numeric value.
        new_value: Comparison-year numeric value.
        decimals: Decimal places in the formatted result.
    Returns:
        A human-readable percentage string, e.g. "5.2%".
    """

    return compute_percentage_change(old_value, new_value, decimals)


# A decoy / auxiliary tool (not required for the optimal plan) -----------------


@_make_tool
def get_average_assumption_value_tool(
    company_id: int, assumption_type_id: int, start_year: int, end_year: int
) -> Optional[float]:
    """Return the average value across a fiscal-year range (inclusive).

    Args:
        company_id: Company ID.
        assumption_type_id: Assumption type ID.
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).
    Returns:
        Average numeric value if data exist, else **None**.
    """

    return get_average_assumption_value(company_id, assumption_type_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Helper to collect all tools for the agent
# ---------------------------------------------------------------------------

def _all_tools() -> List[Tool]:
    """Return the list of Tool objects to register with the agent."""

    return [
        list_company_names_tool,
        get_company_id_tool,
        list_assumption_type_descriptions_tool,
        get_assumption_type_id_tool,
        list_years_with_values_tool,
        get_assumption_value_tool,
        get_all_values_tool,
        compute_percentage_change_tool,
        get_average_assumption_value_tool,  # decoy
    ]


# ---------------------------------------------------------------------------
# Factory that produces the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent instance with our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_all_tools(),
        model=model,
        max_steps=10,  # chain should finish well below this
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – invoked by evaluation harness
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Non-default OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to JSON-serialisable form for debugging
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
