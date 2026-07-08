import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – raised only if evaluation env missing pkg
    raise ImportError(
        "The 'smolagents' package is required to run agent.py. Install it with\n"
        "`pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from tools_augmented)                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_locations,
    find_locations_by_city,
    get_location_details,
    list_facilities_for_location,
    list_measurement_types,
    get_net_square_footage,
    get_gross_square_footage,
    get_employee_count,
)

# ---------------------------------------------------------------------------
# Each callable must be wrapped with @tool and feature a *Google-style*       
# docstring so that smolagents can convert signatures → JSON schema.          
# ---------------------------------------------------------------------------

@_make_tool
def list_all_locations_tool() -> List[int]:
    """Return every ``location_id`` present in the database."""
    return list_all_locations()


@_make_tool
def find_locations_by_city_tool(city: str) -> List[int]:
    """Resolve a city name into one or more ``location_id`` values.

    Args:
        city: A case-insensitive city name, e.g. "alpharetta".

    Returns:
        A list of matching ``location_id`` integers.
    """
    return find_locations_by_city(city)


@_make_tool
def get_location_details_tool(location_id: int) -> dict:
    """Fetch metadata for a location.

    Args:
        location_id: Numeric identifier obtained from ``find_locations_by_city``.

    Returns:
        Dictionary with keys ``city``, ``state``, ``country``.
    """
    return get_location_details(location_id)


@_make_tool
def list_facilities_for_location_tool(location_id: int) -> List[int]:
    """List every facility that belongs to a given location.

    Args:
        location_id: ID returned by ``find_locations_by_city``.

    Returns:
        A list of ``facility_id`` integers.
    """
    return list_facilities_for_location(location_id)


@_make_tool
def list_measurement_types_tool(facility_id: int, as_of_date: str = "2015-12-31") -> List[str]:
    """Enumerate measurement types for a facility on a given date.

    Args:
        facility_id: The facility to inspect.
        as_of_date: Snapshot date in ``YYYY-MM-DD`` format. Default "2015-12-31".

    Returns:
        A list of strings such as ``"net_sqft"`` or ``"gross_sqft"``.
    """
    return list_measurement_types(facility_id, as_of_date)


@_make_tool
def get_net_square_footage_tool(facility_id: int, as_of_date: str = "2015-12-31") -> float:
    """Retrieve **net** square footage for a facility.

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date in ``YYYY-MM-DD`` format. Default "2015-12-31".

    Returns:
        Net square footage as a floating-point number.
    """
    return get_net_square_footage(facility_id, as_of_date)


@_make_tool
def get_gross_square_footage_tool(facility_id: int, as_of_date: str = "2015-12-31") -> float:
    """Retrieve **gross** square footage (usually a distractor).

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date in ``YYYY-MM-DD`` format. Default "2015-12-31".

    Returns:
        Gross square footage as a floating-point number.
    """
    return get_gross_square_footage(facility_id, as_of_date)


@_make_tool
def get_employee_count_tool(facility_id: int, as_of_date: str = "2015-12-31") -> int:
    """Return the number of employees at a facility (pure noise).

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date in ``YYYY-MM-DD`` format. Default "2015-12-31".

    Returns:
        Employee head-count as an integer.
    """
    return get_employee_count(facility_id, as_of_date)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent                                         
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a smolagents ``ToolCallingAgent`` wired with our tools.

    Args:
        model_name: Hugging Face / OpenAI chat model id.
        api_key: OpenAI API key if required by the backend.
        api_base: Optional alternative base URL.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """
    tool_objects = [
        list_all_locations_tool,
        find_locations_by_city_tool,
        get_location_details_tool,
        list_facilities_for_location_tool,
        list_measurement_types_tool,
        get_net_square_footage_tool,
        get_gross_square_footage_tool,
        get_employee_count_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=20,  # high verbosity → easier debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point                                                            
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on a system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run the facilities-ratio QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full agent output & reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env var set)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt_path = Path(args.system_prompt_file)
    if not system_prompt_path.exists():
        sys.exit(f"System prompt file not found: {system_prompt_path}")
    system_prompt = system_prompt_path.read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],  # ensure JSON serialisable
        "tool_calls": getattr(result, "tool_calls", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()