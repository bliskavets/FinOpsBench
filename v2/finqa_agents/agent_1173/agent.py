import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected to exist in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific low-level functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_business_units,
    get_business_unit_id,
    list_fiscal_years_for_unit,
    get_quarterly_revenues,
    compute_annual_revenue,
    get_quarterly_revenue_for_all_units,
)

###############################################################################
# Wrap each low-level function with a @tool decorator so the LLM can call them
###############################################################################

@_make_tool
def list_all_business_units_tool() -> List[str]:
    """Return the names of every business unit stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list with business-unit names.
    """
    return list_all_business_units()


@_make_tool
def get_business_unit_id_tool(business_unit_name: str) -> int:
    """Resolve a business-unit name to its internal identifier.

    Args:
        business_unit_name (str): Human-readable name, e.g. "Treasury Services".

    Returns:
        int: Surrogate primary-key identifier for the requested business unit.
    """
    return get_business_unit_id(business_unit_name)


@_make_tool
def list_fiscal_years_for_unit_tool(business_unit_id: int) -> List[int]:
    """List all fiscal years that contain revenue data for a business unit.

    Args:
        business_unit_id (int): ID obtained via ``get_business_unit_id_tool``.

    Returns:
        List[int]: Sorted list of fiscal years, e.g. [2001, 2002, 2003].
    """
    return list_fiscal_years_for_unit(business_unit_id)


@_make_tool
def get_quarterly_revenues_tool(business_unit_id: int, fiscal_year: int) -> Dict[int, float]:
    """Retrieve quarterly revenues for a single business unit and year.

    Args:
        business_unit_id (int): Surrogate key of the business unit.
        fiscal_year (int): Four-digit fiscal year, e.g. 2003.

    Returns:
        Dict[int, float]: Mapping {quarter (1-4): revenue_in_millions}.
    """
    return get_quarterly_revenues(business_unit_id, fiscal_year)


@_make_tool
def compute_annual_revenue_tool(business_unit_id: int, fiscal_year: int) -> float:
    """Compute the total annual revenue for a business unit.

    Args:
        business_unit_id (int): Value from ``get_business_unit_id_tool``.
        fiscal_year (int): Four-digit year for which to aggregate revenue.

    Returns:
        float: Annual revenue expressed in millions of USD.
    """
    return compute_annual_revenue(business_unit_id, fiscal_year)


@_make_tool
def get_quarterly_revenue_for_all_units_tool(fiscal_year: int, fiscal_quarter: int) -> List[Tuple[str, float]]:
    """Return revenues for all business units for a specific quarter.

    Args:
        fiscal_year (int): Four-digit year (e.g. 2003).
        fiscal_quarter (int): Quarter index 1-4.

    Returns:
        List[Tuple[str, float]]: List of (business_unit_name, revenue_millions).
    """
    return get_quarterly_revenue_for_all_units(fiscal_year, fiscal_quarter)

###############################################################################
# Helper – build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to the above tools.

    Args:
        model_name (str): Chat-model name (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Alternate API base URL, if any.

    Returns:
        ToolCallingAgent: Configured agent ready for inference.
    """
    tool_objects = [
        list_all_business_units_tool,
        get_business_unit_id_tool,
        list_fiscal_years_for_unit_tool,
        get_quarterly_revenues_tool,
        compute_annual_revenue_tool,
        get_quarterly_revenue_for_all_units_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,           # generous step budget
        verbosity_level=20,     # include tool traces in verbose JSON
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent, save concise and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the Treasury & Securities Services QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolCallingAgentResult

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
