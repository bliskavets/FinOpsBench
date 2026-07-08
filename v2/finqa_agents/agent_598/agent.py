import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides smolagents
    raise ImportError(
        "The `smolagents` package is required to run this script. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions_with_asset,
    get_asset_amount_for_acquisition,
    get_asset_useful_life,
    get_acquisition_region,
    list_all_asset_types,
)

# ---------------------------------------------------------------------------
#                Tool wrappers (with COMPLETE docstrings)                   
# ---------------------------------------------------------------------------


@_tool
def list_acquisitions_with_asset_tool(asset_type: str) -> List[str]:
    """Return the names of all acquisitions that contain the specified asset.

    Args:
        asset_type: The label of the intangible asset (e.g., "customer-related intangible assets").

    Returns:
        A list of acquisition names (strings) where *asset_type* appears in the
        purchase-price allocation schedule. The list is sorted alphabetically.
    """
    return list_acquisitions_with_asset(asset_type)


@_tool
def get_asset_amount_for_acquisition_tool(acquisition_name: str, asset_type: str) -> float:
    """Return the amount (in thousands of USD) allocated to an asset in a given acquisition.

    Args:
        acquisition_name: Name of the business combination / acquisition (case-insensitive).
        asset_type:      The intangible-asset label to look for.

    Returns:
        The monetary amount **in thousands of dollars** that was assigned to
        *asset_type* in the specified acquisition. If no such record exists,
        the tool returns **null** (JSON *null*).
    """
    return get_asset_amount_for_acquisition(acquisition_name, asset_type)  # type: ignore[return-value]


@_tool
def get_asset_useful_life_tool(asset_type: str) -> int:
    """Retrieve the amortisation period (useful life) for a particular asset type.

    Args:
        asset_type: The intangible-asset label whose useful life is requested.

    Returns:
        The amortisation period in **years**. A value of ``0`` indicates the
        asset is non-amortisable (e.g., goodwill). ``null`` is returned if the
        asset type is unknown.
    """
    return get_asset_useful_life(asset_type)  # type: ignore[return-value]


# -------------  Supplementary / distraction tools  ------------------------


@_tool
def get_acquisition_region_tool(acquisition_name: str) -> Optional[str]:
    """Return the geographical region tag for a specific acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        Region string such as "APAC", "EMEA", etc., or ``null`` if the
        acquisition cannot be found.
    """
    return get_acquisition_region(acquisition_name)  # type: ignore[return-value]


@_tool
def list_all_asset_types_tool() -> List[str]:
    """List every distinct asset type present in the database.

    Returns:
        A lexicographically sorted list of asset-type strings. Mainly useful for
        exploration and therefore **not required** for solving the task at
        hand.
    """
    return list_all_asset_types()


# ---------------------------------------------------------------------------
#                      Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the finance tools.

    Args:
        model_name: Name / ID of the chat model to use via *smolagents*.
        api_key:    OpenAI (or compatible) API key.
        api_base:   Optional custom API base URL.

    Returns:
        An instance of ``ToolCallingAgent`` ready for execution.
    """

    tool_registry = [
        list_acquisitions_with_asset_tool,
        get_asset_amount_for_acquisition_tool,
        get_asset_useful_life_tool,
        get_acquisition_region_tool,
        list_all_asset_types_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,          # optimal path uses ~4 steps; allow head-room
        verbosity_level=20,    # print reasoning & tool calls (handy for debug)
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#                                CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist results."""

    parser = argparse.ArgumentParser(description="Run the financial amortisation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be saved")
    parser.add_argument("--output_verbose", required=True, help="Path for the JSON trace of the agent run")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": result.messages,  # already JSON-serialisable via smolagents
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()