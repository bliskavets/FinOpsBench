import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – should exist in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Please make "
        "sure it is available in your environment before running the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Business-logic helpers (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_by_year_range,
    list_component_types,
    get_acquisition_year,
    get_components_for_acquisition,
    get_component_amount,
    get_amount_by_category,
    calculate_percentage,
    get_total_consideration,
    get_acquired_technology_amount,
)

################################################################################
# Tool wrappers – every function is decorated with @tool from *smolagents*.   #
# Each docstring **must** describe every argument so that JSON-schema          #
# generation succeeds.                                                         #
################################################################################


@_make_tool
def list_acquisitions_by_year_range_tool(start_year: int, end_year: int) -> List[str]:
    """Return every acquisition name that closed between *start_year* and
    *end_year* (both inclusive).

    Args:
        start_year: The first year of the range (inclusive).
        end_year:   The last year of the range (inclusive).

    Returns:
        A list of acquisition names sorted alphabetically.
    """
    return list_acquisitions_by_year_range(start_year, end_year)


@_make_tool
def list_component_types_tool() -> List[str]:
    """Return all distinct component-type names that can appear within an
    acquisition (e.g., goodwill, tradename).

    Returns:
        A list of component-type names sorted alphabetically.
    """
    return list_component_types()


@_make_tool
def get_acquisition_year_tool(acquisition_name: str) -> Optional[int]:
    """Return the fiscal year in which *acquisition_name* closed.

    Args:
        acquisition_name: Exact name of the acquisition to look up.

    Returns:
        The closing fiscal year, or *None* if the acquisition is unknown.
    """
    return get_acquisition_year(acquisition_name)


@_make_tool
def get_components_for_acquisition_tool(acquisition_name: str) -> List[tuple]:
    """Return every (component_name, amount_millions) pair recorded for
    *acquisition_name*.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        A list of tuples, each containing the component name and its amount
        in millions of USD.
    """
    return get_components_for_acquisition(acquisition_name)


@_make_tool
def get_component_amount_tool(acquisition_name: str, component_name: str) -> Optional[float]:
    """Return the monetary amount (in millions of USD) allocated to
    *component_name* within *acquisition_name*.

    Args:
        acquisition_name: Exact acquisition name.
        component_name:   The component to look up (case-insensitive).

    Returns:
        The amount in millions, or *None* if the component is absent.
    """
    return get_component_amount(acquisition_name, component_name)


@_make_tool
def get_amount_by_category_tool(acquisition_name: str, category: str) -> Optional[float]:
    """Return the aggregate amount (in millions) of all components that belong
    to *category* for *acquisition_name*.

    Args:
        acquisition_name: Exact name of the acquisition.
        category:         Component category (e.g., "intangible", "tangible").

    Returns:
        Sum of amounts in millions, or *None* if no component of that category
        exists for the acquisition.
    """
    return get_amount_by_category(acquisition_name, category)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Convert a fraction into a human-readable percentage string.

    Args:
        numerator:   Numerator of the fraction.
        denominator: Denominator of the fraction (must be non-zero).
        decimals:    Number of decimal places to include (default is 1).

    Returns:
        Formatted percentage string, e.g., "14.6%".
    """
    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def get_total_consideration_tool(acquisition_name: str) -> Optional[float]:
    """Return the amount (in millions) labelled "total consideration" for
    *acquisition_name*.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        Amount in millions, or *None* if the line item is missing.
    """
    return get_total_consideration(acquisition_name)


@_make_tool
def get_acquired_technology_amount_tool(acquisition_name: str) -> Optional[float]:
    """Return the amount (in millions) allocated to "acquired technology" for
    *acquisition_name*.

    Args:
        acquisition_name: Exact name of the acquisition.

    Returns:
        Amount in millions, or *None* if the line item is missing.
    """
    return get_acquired_technology_amount(acquisition_name)


###############################################################################
# Helper to assemble the ToolCallingAgent                                    #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to every wrapper defined above."""

    tool_functions = [
        list_acquisitions_by_year_range_tool,
        list_component_types_tool,
        get_acquisition_year_tool,
        get_components_for_acquisition_tool,
        get_component_amount_tool,
        get_amount_by_category_tool,
        calculate_percentage_tool,
        get_total_consideration_tool,
        get_acquired_technology_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_functions,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
