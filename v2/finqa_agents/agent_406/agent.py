import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

###############################################################################
# External dependency – *smolagents*
###############################################################################
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "This script requires the 'smolagents' package. Install it via `pip install smolagents`."
    ) from exc

###############################################################################
# Domain-specific helper functions (imported from *tools_augmented.py*)
###############################################################################
from tools_augmented import (
    list_hedge_ids_by_designation,
    list_years_with_valuations,
    aggregate_hedge_values,
    calculate_percentage_change,
    get_hedge_fair_value,
    get_hedge_metadata,
    list_all_designations,
)

###############################################################################
# Wrap helper functions as *smolagents* tools.
# ---------------------------------------------------------------------------
# NOTE:  The smolagents @tool wrapper requires docstrings that enumerate each
#        argument under an "Args:" section.  Omitting those causes a runtime
#        DocstringParsingException.  Therefore we provide fully-structured
#        docstrings below.
###############################################################################


@_make_tool
def list_hedge_ids_by_designation_tool(designation: str, active_only: bool = True) -> List[int]:
    """Return hedge-IDs that match *designation*.

    Args:
        designation: Hedge designation such as "cash_flow", "fair_value", etc.
        active_only: If ``True`` (default) only hedges whose *active* flag is 1
            are returned.  When ``False`` inactive hedges are also included.

    Returns:
        A list of integer hedge IDs.
    """
    return list_hedge_ids_by_designation(designation, active_only)


@_make_tool
def list_years_with_valuations_tool(hedge_ids: List[int]) -> List[int]:
    """List distinct fiscal years that contain valuations for the supplied hedges.

    Args:
        hedge_ids: A list of hedge IDs for which the caller wants to know the
            available valuation years.

    Returns:
        A sorted list of distinct years (as integers).
    """
    return list_years_with_valuations(hedge_ids)


@_make_tool
def aggregate_hedge_values_tool(hedge_ids: List[int], year: int) -> float:
    """Sum fair-value amounts across several hedges for a single year.

    Args:
        hedge_ids: List of hedge IDs to aggregate.
        year: Fiscal year for which the aggregation is required.

    Returns:
        Aggregate fair value (in USD millions) for the specified hedges/year.
    """
    return aggregate_hedge_values(hedge_ids, year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute percentage change from *old_value* → *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against *old_value*.
        decimals:   Number of decimal places to round the percentage to.

    Returns:
        Formatted percentage change string, e.g. "-5.8%".
    """
    return calculate_percentage_change(old_value, new_value, decimals)


# Optional / informational helpers (not required for the optimal path) ---------


@_make_tool
def get_hedge_fair_value_tool(hedge_id: int, year: int) -> float:
    """Return the individual hedge fair-value for a given year.

    Args:
        hedge_id: Numeric hedge identifier.
        year: Fiscal year.

    Returns:
        Fair value in USD millions.
    """
    return get_hedge_fair_value(hedge_id, year)


@_make_tool
def get_hedge_metadata_tool(hedge_id: int) -> dict:
    """Fetch descriptive metadata for a hedge (designation, name, etc.).

    Args:
        hedge_id: Numeric hedge identifier.

    Returns:
        A dictionary with metadata fields.
    """
    return get_hedge_metadata(hedge_id)


@_make_tool
def list_all_designations_tool() -> List[str]:
    """Return all distinct hedge designations in the database.

    Returns:
        List of designation strings.
    """
    return list_all_designations()

###############################################################################
# Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: OpenAI chat model ID (defaults to ``gpt-3.5-turbo-0613``).
        api_key:    OpenAI API key (optional, environment may supply it).
        api_base:   Custom API base URL (optional).

    Returns:
        A fully-initialised ToolCallingAgent ready for ``run(system_prompt)``.
    """

    tools = [
        list_hedge_ids_by_designation_tool,
        list_years_with_valuations_tool,
        aggregate_hedge_values_tool,
        calculate_percentage_change_tool,
        # Extras
        get_hedge_fair_value_tool,
        get_hedge_metadata_tool,
        list_all_designations_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep execution log concise
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(
        description="Execute the financial QA agent to answer the cash-flow-hedge question."
    )
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Handle both dict and object return structures gracefully
    if isinstance(result, dict):
        final_output = str(result.get("output", "")).strip()
        messages: Any = result.get("messages", [])
    else:
        final_output = str(getattr(result, "output", "")).strip()
        messages = getattr(result, "messages", [])

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_output, encoding="utf-8")

    verbose_payload = {
        "output": final_output,
        "messages": messages,
    }
    # default=str ensures any non-serialisable objects (e.g. datetime) are stringified
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()