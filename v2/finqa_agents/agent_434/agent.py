import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_region,
    get_asset_breakdown,
    get_assets_by_category,
    get_total_amount,
    get_tangible_asset_value,
    get_total_assets_value,
)

###############################################################################
# Tool wrappers (each gets converted into a JSON-schema aware ``Tool`` object)
###############################################################################

@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions present in the database.

    Returns:
        A list of acquisition names (strings) sorted alphabetically.
    """
    return list_acquisitions()


@_make_tool
def get_acquisition_region_tool(acquisition_name: str) -> str:
    """Return the geographical region for a given acquisition.

    Args:
        acquisition_name: The human-readable name of the acquisition
            (e.g., "GPAP Philippines").

    Returns:
        The region name (for example, "Asia-Pacific").
    """
    return get_acquisition_region(acquisition_name)


@_make_tool
def get_asset_breakdown_tool(acquisition_name: str) -> Dict[str, float]:
    """Return a mapping of *all* asset line items to their amounts.

    Args:
        acquisition_name: Name identifying the acquisition of interest.

    Returns:
        Dictionary where each key is an asset line (lower-case string) and
        each value is the allocated amount (float, same units as stored in DB).
    """
    return get_asset_breakdown(acquisition_name)


@_make_tool
def get_assets_by_category_tool(acquisition_name: str, category_name: str) -> Dict[str, float]:
    """Filter an acquisition’s asset lines by *category*.

    Args:
        acquisition_name: The acquisition whose assets should be inspected.
        category_name: The asset category to filter by (e.g., "Tangible" or
            "Intangible").  Case-insensitive.

    Returns:
        Mapping of asset line → amount limited to the requested category.
    """
    return get_assets_by_category(acquisition_name, category_name=category_name)


@_make_tool
def get_total_amount_tool(asset_amount_mapping: Dict[str, float]) -> float:
    """Sum the numeric values contained in a mapping.

    Args:
        asset_amount_mapping: Dictionary that maps any keys to numeric values
            (floats).  Typically produced by another tool such as
            ``get_assets_by_category_tool``.

    Returns:
        The arithmetic sum of the values in the mapping.
    """
    return get_total_amount(asset_amount_mapping)


@_make_tool
def get_tangible_asset_value_tool(acquisition_name: str) -> float:
    """Return the *aggregate* amount of tangible assets for an acquisition.

    Args:
        acquisition_name: The name of the acquisition (case-insensitive).

    Returns:
        Total value of tangible assets (float).
    """
    return get_tangible_asset_value(acquisition_name)


@_make_tool
def get_total_assets_value_tool(acquisition_name: str) -> float:
    """Return the amount recorded under the line item “total assets acquired”.

    Args:
        acquisition_name: Name of the acquisition whose total is requested.

    Returns:
        The amount under “total assets acquired”.
    """
    return get_total_assets_value(acquisition_name)


###############################################################################
# Helper: build the ToolCallingAgent wired to our custom tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a smolagents ``ToolCallingAgent``.

    Args:
        model_name: Identifier of the chat model (default: OpenAI gpt-3.5-turbo-0613).
        api_key:    Optional API key if the backend requires authentication.
        api_base:   Optional alternate API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """

    tools: List[Tool] = [
        list_acquisitions_tool,
        get_acquisition_region_tool,
        get_asset_breakdown_tool,
        get_assets_by_category_tool,
        get_total_amount_tool,
        get_tangible_asset_value_tool,
        get_total_assets_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,      # keep stdout concise; full trace saved separately
        return_full_result=True,
    )
    return agent


###############################################################################
# Command-line interface
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent’s final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier")
    parser.add_argument("--api_key", default=None, help="API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # The smolagents RunResult exposes .output (final answer) and .messages (history)
    final_answer: str = str(getattr(run_result, "output", "")).strip()
    messages: List[Any] = list(getattr(run_result, "messages", []))

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
