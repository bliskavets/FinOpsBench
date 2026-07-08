import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as err:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required at run-time. Ensure it is "
        "installed inside the execution environment."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helpers (implemented in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    count_region_facilities,
    compute_percentage,
    list_legal_case_statuses,
    count_legal_cases,
)

###############################################################################
# Wrap raw Python callables as *smolagents* Tools
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographic regions present in the database."""

    return list_regions()


@_make_tool
def count_region_facilities_tool(region: str, year: int, ownership: str) -> int:
    """Count facilities in *region* with the specified *ownership* during *year*.

    Args:
        region:    Region name as returned by `list_regions()`.
        year:      Snapshot year (e.g., **2017**).
        ownership: Either "Owned" or "Leased" (case-insensitive).

    Returns:
        The number of facilities that match the criteria.
    """

    return count_region_facilities(region, year=year, ownership=ownership)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Express *numerator/denominator* as a percentage string.

    Args:
        numerator:   Part value.
        denominator: Whole value (must be non-zero).
        decimals:    Number of decimal places to round to (default **2**).

    Returns:
        A string like "3.61%".
    """

    return compute_percentage(numerator, denominator, decimals=decimals)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools – **not required** for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def list_legal_case_statuses_tool() -> List[str]:
    """Return the distinct legal-case status categories present in the DB."""

    return list_legal_case_statuses()


@_make_tool
def count_legal_cases_tool(region: str, status: Optional[str] = None) -> int:
    """Count legal cases in *region*, optionally filtered by *status*.

    Args:
        region: Geographic region name as returned by `list_regions()`.
        status: Specific case status to filter on (e.g., "Open").  If **None**
                all statuses are included.

    Returns:
        The number of legal cases satisfying the input criteria.
    """

    return count_legal_cases(region, status=status)


###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired to our tools."""

    tools = [
        list_regions_tool,
        count_region_facilities_tool,
        compute_percentage_tool,
        list_legal_case_statuses_tool,  # noise
        count_legal_cases_tool,         # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,  # store rich trace in verbose output
        return_full_result=True,
    )


###############################################################################
# CLI entry-point expected by the evaluation harness
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(description="Run the LLM agent on the facilities question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file for the agent's full reasoning / tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Create agent and run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # `ToolCallingAgent.run()` returns an object with an `.output` attribute.
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip(), encoding="utf-8")

    # Store full result (messages, reasoning, etc.) as JSON for debugging
    verbose_payload: Any = {
        "output": final_answer,
        "raw_result": str(result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()