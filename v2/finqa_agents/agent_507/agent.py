import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval environment
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented toolset) ---------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_region_codes,
    get_facility_ids_for_region,
    get_facility_type_code,
    list_all_facility_type_codes,
    manufacturing_type_codes,
    count_manufacturing_facilities_in_region,
    total_manufacturing_facility_count,
    count_all_facilities_in_region,
    global_facility_count_including_warehouses,
)

###############################################################################
# Wrapper section – each business function is exposed as a smolagents *Tool* ##
###############################################################################


@_make_tool
def list_region_codes_tool() -> List[str]:
    """Retrieve all *active* region codes.

    Returns:
        A list of region codes (e.g., ["ASIA", "EU", ...]).
    """
    return list_region_codes()


@_make_tool
def get_facility_ids_for_region_tool(region_code: str, include_inactive: bool = False) -> List[int]:
    """Return IDs of facilities (plants + warehouses) in a region.

    Args:
        region_code: The region whose facilities you want to fetch (case-insensitive,
            e.g., "EU").
        include_inactive: When *True* the function also returns inactive sites.
            Defaults to *False* – only active facilities are considered.

    Returns:
        A list of integer facility IDs belonging to *region_code*.
    """
    return get_facility_ids_for_region(region_code, include_inactive)


@_make_tool
def get_facility_type_code_tool(facility_id: int) -> str:
    """Get the *type code* for a facility.

    Args:
        facility_id: The numeric ID of the facility.

    Returns:
        The facility-type code, e.g. "FULLY_INTEGRATED" or "WAREHOUSE_ONLY".
    """
    return get_facility_type_code(facility_id)


@_make_tool
def list_all_facility_type_codes_tool() -> List[str]:
    """List every known facility-type code.

    Returns:
        A list with all facility-type codes present in the database (manufacturing
        and non-manufacturing).
    """
    return list_all_facility_type_codes()


@_make_tool
def manufacturing_type_codes_tool() -> List[str]:
    """Return the subset of facility-type codes that count as *manufacturing*.

    Returns:
        The list of codes (e.g., ["FULLY_INTEGRATED", "MAKE_PACK", "OTHER"]).
    """
    return manufacturing_type_codes()


@_make_tool
def count_manufacturing_facilities_in_region_tool(region_code: str) -> int:
    """Directly count manufacturing facilities (warehouses excluded) in a region.

    Args:
        region_code: Target region code (e.g., "EU").

    Returns:
        Number of manufacturing facilities within the region.
    """
    return count_manufacturing_facilities_in_region(region_code)


@_make_tool
def total_manufacturing_facility_count_tool() -> int:
    """Return the world-wide number of manufacturing facilities (warehouses excluded).

    Returns:
        Total manufacturing facility count globally.
    """
    return total_manufacturing_facility_count()

# -------------------------- Distractor helpers -------------------------------


@_make_tool
def count_all_facilities_in_region_tool(region_code: str) -> int:
    """Count *all* active facilities in a region (warehouses included).

    Args:
        region_code: Region code for which to perform the count.

    Returns:
        Total number of active facilities (manufacturing + warehouses) in the region.
    """
    return count_all_facilities_in_region(region_code)


@_make_tool
def global_facility_count_including_warehouses_tool() -> int:
    """Return the global count of *all* active facilities (warehouses included).

    Returns:
        Worldwide facility count including warehouses.
    """
    return global_facility_count_including_warehouses()


# ---------------------------------------------------------------------------
# Agent builder ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our toolset.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: OpenAI API key (if required by the execution environment).
        api_base: Optional custom API base URL.

    Returns:
        A configured *ToolCallingAgent* ready for inference.
    """

    tool_objects: List[Tool] = [
        list_region_codes_tool,
        get_facility_ids_for_region_tool,
        get_facility_type_code_tool,
        list_all_facility_type_codes_tool,
        manufacturing_type_codes_tool,
        count_manufacturing_facilities_in_region_tool,
        total_manufacturing_facility_count_tool,
        count_all_facilities_in_region_tool,
        global_facility_count_including_warehouses_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # emit reasoning chain to verbose output file
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Launch the LLM agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the manufacturing-share QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent ----------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    # Serialise verbose info as JSON so that it is easily machine-readable
    verbose_payload = {
        "final_answer": agent_result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
