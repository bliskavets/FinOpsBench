import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_lease_types,
    get_lease_summary_ids_by_type,
    get_year_amount_pairs_for_summary,
    get_lease_amount_for_year,
    compute_percentage_change,
    get_operating_lease_amount_for_year,
    aggregate_total_expense_by_type,
)

# ---------------------------------------------------------------------------
# Thin wrappers around the helper functions ➜ turned into "tools" for the LLM
# NOTE:  *Every* argument appearing in the function signature **must** have a
#        corresponding entry in the "Args:" section of the docstring – this is
#        mandatory for the JSON-schema generation performed by *smolagents*.
# ---------------------------------------------------------------------------

@make_tool
def list_available_lease_types_tool() -> List[str]:
    """Return every lease category recorded in the database.

    Returns:
        list[str]: Distinct lease categories such as "operating lease" or
            "finance lease".
    """
    return list_available_lease_types()


@make_tool
def get_lease_summary_ids_by_type_tool(lease_type: str) -> List[int]:
    """Obtain the internal summary-id(s) for a given lease category.

    Args:
        lease_type (str): The lease category of interest, e.g. "operating lease".

    Returns:
        list[int]: One or more identifiers that can be used in subsequent calls
            to fetch yearly amounts.
    """
    return get_lease_summary_ids_by_type(lease_type)


@make_tool
def get_year_amount_pairs_for_summary_tool(summary_id: int) -> List[Tuple[int, float]]:
    """Return all (year, amount-in-millions) pairs for the specified summary.

    Args:
        summary_id (int): Identifier obtained from
            ``get_lease_summary_ids_by_type_tool``.

    Returns:
        list[tuple[int, float]]: Each tuple contains (fiscal_year, amount_million).
    """
    return get_year_amount_pairs_for_summary(summary_id)


@make_tool
def get_lease_amount_for_year_tool(summary_id: int, year: int) -> float:
    """Retrieve the lease-expense figure for a single fiscal year.

    Args:
        summary_id (int): Identifier for the desired lease category summary.
        year (int): Fiscal year, e.g. 2012.

    Returns:
        float: Lease expense in millions of USD for the given year and summary.
    """
    return get_lease_amount_for_year(summary_id, year)


@make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The newer data point.
        old_value (float): The older data point to compare against.

    Returns:
        float: Percentage change expressed as a positive/negative number.
    """
    return compute_percentage_change(new_value, old_value)


@make_tool
def get_operating_lease_amount_for_year_tool(year: int) -> float:
    """Shortcut to directly fetch the operating-lease amount for a year.

    Args:
        year (int): Fiscal year, e.g. 2011.

    Returns:
        float: Operating-lease expense (millions USD) for the specified year.
    """
    return get_operating_lease_amount_for_year(year)


@make_tool
def aggregate_total_expense_by_type_tool(lease_type: str) -> Dict[int, float]:
    """Aggregate total lease expense by year for a given lease category.

    Args:
        lease_type (str): Lease category such as "finance lease".

    Returns:
        dict[int, float]: Mapping of {year ➜ aggregated amount in millions}.
    """
    return aggregate_total_expense_by_type(lease_type)


# List of all exposed tools --------------------------------------------------
TOOLS: List[Tool] = [
    list_available_lease_types_tool,
    get_lease_summary_ids_by_type_tool,
    get_year_amount_pairs_for_summary_tool,
    get_lease_amount_for_year_tool,
    compute_percentage_change_tool,
    get_operating_lease_amount_for_year_tool,
    aggregate_total_expense_by_type_tool,
]

# ---------------------------------------------------------------------------
# Factory to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our toolset.

    Args:
        model_name (str): Chat-model name, e.g. "gpt-3.5-turbo-0613".
        api_key (str | None): Provider API key.
        api_base (str | None): Optional custom base URL.

    Returns:
        ToolCallingAgent: Configured agent ready for execution.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,           # ample for a multi-hop chain
        return_full_result=True,
        verbosity_level=20,
    )


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – entry-point
    parser = argparse.ArgumentParser(description="Run the lease-expense QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the model provider")
    parser.add_argument("--output", required=True, help="File to write ONLY the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs (plain answer & verbose trace)
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
