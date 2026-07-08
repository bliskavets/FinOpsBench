import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents                                             
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore
except ImportError as exc:  # pragma: no cover – provided in eval environment
    raise ImportError(
        "The 'smolagents' package is required at evaluation time. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – augmented nuclear-plant toolset                     
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_plants_by_name,
    get_acquisitions_for_plant,
    get_latest_acquisition_by_acquirer,
    get_all_licenses_for_plant,
    get_current_license_expiry,
    extract_year,
    years_between,
    get_market_description,   # distraction
    get_reactor_capacity,     # distraction
)

###############################################################################
# smolagents-compatible wrappers                                              #
###############################################################################


@_tool
def search_plants_by_name_tool(partial_name: str) -> List[str]:
    """Find plant names containing the provided substring.

    Args:
        partial_name: A case-insensitive substring to look for in plant names.

    Returns:
        A list of matching plant names sorted alphabetically.
    """
    return search_plants_by_name(partial_name)


@_tool
def get_acquisitions_for_plant_tool(plant_name: str) -> List[Dict[str, Any]]:
    """Retrieve all acquisition records for a given plant.

    Args:
        plant_name: The exact name of the nuclear plant (e.g., ``"Pilgrim"``).

    Returns:
        A list of dictionaries where each dictionary contains the keys
        ``acquirer``, ``acquisition_dt`` and ``amount_usd``.
    """
    return get_acquisitions_for_plant(plant_name)


@_tool
def get_latest_acquisition_by_acquirer_tool(
    plant_name: str, acquirer: str = "Entergy Corporation"
) -> str:
    """Return Entergy's most recent acquisition date for the plant.

    Args:
        plant_name: Exact nuclear-plant name.
        acquirer:   Name of the acquiring entity. Defaults to
                     ``"Entergy Corporation"``.

    Returns:
        ISO-formatted date string (``YYYY-MM-DD``) of the latest matching
        acquisition.
    """
    return get_latest_acquisition_by_acquirer(plant_name, acquirer)


@_tool
def get_all_licenses_for_plant_tool(plant_name: str) -> List[Dict[str, Any]]:
    """Return every licence record for the specified plant.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        A list of dictionaries, each containing ``license_type``, ``start_dt``,
        ``expiry_dt`` and ``status``.
    """
    return get_all_licenses_for_plant(plant_name)


@_tool
def get_current_license_expiry_tool(plant_name: str) -> str:
    """Get the expiry date of the plant's *current* operating licence.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        ISO-formatted date string (``YYYY-MM-DD``) representing the NRC
        operating-licence expiry date currently in force.
    """
    return get_current_license_expiry(plant_name)


@_tool
def extract_year_tool(date_string: str) -> int:
    """Extract the calendar year component from an ISO date string.

    Args:
        date_string: ISO date string (``YYYY-MM-DD``).

    Returns:
        Four-digit integer year (e.g., ``2012``).
    """
    return extract_year(date_string)


@_tool
def years_between_tool(start_year: int, end_year: int) -> int:
    """Compute the difference in years between two calendar years.

    Args:
        start_year: The earlier year (e.g., acquisition year).
        end_year:   The later year (e.g., licence-expiry year).

    Returns:
        ``end_year - start_year`` as a non-negative integer.
    """
    return years_between(start_year, end_year)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################


@_tool
def get_market_description_tool(market_code: str) -> str:
    """Return a human-readable description for a wholesale-power market.

    Args:
        market_code: Market identifier such as ``"ISO-NE"`` or ``"NYISO"``.

    Returns:
        Short textual description of the market. *Not required for the
        benchmark answer; provided as a decoy.*
    """
    return get_market_description(market_code)


@_tool
def get_reactor_capacity_tool(plant_name: str) -> int:
    """Return the gross electrical capacity (MW) of the specified reactor.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        Integer capacity in megawatts. *Decoy function – not needed for the
        lease-length calculation.*
    """
    return get_reactor_capacity(plant_name)

###############################################################################
# Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name: Name/ID of the chat model (e.g., ``"gpt-3.5-turbo"``).
        api_key:    Optional API key if required by the backend.
        api_base:   Optional alternative API base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """

    tool_objects: List[Tool] = [
        # Core tools (sufficient for the optimal plan)
        search_plants_by_name_tool,
        get_acquisitions_for_plant_tool,
        get_latest_acquisition_by_acquirer_tool,
        get_all_licenses_for_plant_tool,
        get_current_license_expiry_tool,
        extract_year_tool,
        years_between_tool,
        # Distractions
        get_market_description_tool,
        get_reactor_capacity_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            #
###############################################################################


def main() -> None:
    """Run the agent on the supplied system prompt and persist its outputs."""

    parser = argparse.ArgumentParser(description="Execute the nuclear-lease QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI style)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")

    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # Build agent & run
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # Ensure the final answer is written as text regardless of original type
    final_answer_str = str(result.output).strip()
    Path(args.output).write_text(final_answer_str)

    # Save verbose artefacts for grading / debugging
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()
