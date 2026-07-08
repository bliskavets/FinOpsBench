import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents imports – made available by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided in the eval container
    raise ImportError(
        "The 'smolagents' library is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (wrapped versions of functions from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_asset_id,
    list_assets_with_impairments,
    get_impairment_amount,
    get_total_impairments,
    get_assets_in_segment,
    get_impairment_years_for_asset,
)

###############################################################################
# Tool wrappers – these are exposed to the language-model agent              #
###############################################################################

@make_tool
def find_asset_id_tool(asset_name: str) -> int:
    """Return the internal numeric identifier for an asset.

    Args:
        asset_name: The exact asset name to look up (case-sensitive).

    Returns:
        The unique numeric ID assigned to the asset, or **-1** if the asset
        does not exist in the database.
    """
    return find_asset_id(asset_name)


@make_tool
def list_assets_with_impairments_tool(fiscal_year: int) -> List[str]:
    """List every asset that recognised an impairment in the specified year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., ``2010``).

    Returns:
        A list of asset names that booked *any* impairment in that year.
    """
    return list_assets_with_impairments(fiscal_year)


@make_tool
def get_impairment_amount_tool(
    asset_name: str,
    fiscal_year: int,
    impairment_type: Optional[str] = None,
) -> float:
    """Retrieve the impairment amount for an asset and year.

    Args:
        asset_name: Name of the asset (e.g., ``"Deepwater"``).
        fiscal_year: Four-digit fiscal year.
        impairment_type: Optional filter (``"Asset"``, ``"Goodwill"``, etc.).
            If omitted, amounts across **all** impairment types are summed.

    Returns:
        Impairment amount in **millions of USD**; returns ``0.0`` if none.
    """
    return get_impairment_amount(asset_name, fiscal_year, impairment_type)


@make_tool
def get_total_impairments_tool(
    fiscal_year: int,
    impairment_type: Optional[str] = None,
) -> float:
    """Return the company-wide total impairments for a year.

    Args:
        fiscal_year: Four-digit fiscal year.
        impairment_type: Optional impairment type filter.  When ``None`` the
            sum across all types is returned.

    Returns:
        Total impairments in **millions of USD** for the requested year.
    """
    return get_total_impairments(fiscal_year, impairment_type)


@make_tool
def get_assets_in_segment_tool(segment_name: str) -> List[str]:
    """List all assets that belong to a business segment (helper / distractor).

    Args:
        segment_name: Full segment name as stored in the database.

    Returns:
        Asset names that belong to the specified segment.
    """
    return get_assets_in_segment(segment_name)


@make_tool
def get_impairment_years_for_asset_tool(asset_name: str) -> List[int]:
    """List every fiscal year in which a given asset recorded impairments.

    Args:
        asset_name: Name of the asset.

    Returns:
        Sorted list of fiscal years (ints).
    """
    return get_impairment_years_for_asset(asset_name)


###############################################################################
# Agent factory                                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired up with our finance-domain tools.

    Args:
        model_name: OpenAI-compatible chat model ID.
        api_key:    API key for the model provider (if required by runner).
        api_base:   Optional alternate base URL for the API.

    Returns:
        An initialised :class:`~smolagents.ToolCallingAgent` instance.
    """

    tool_objects = [
        find_asset_id_tool,
        list_assets_with_impairments_tool,
        get_impairment_amount_tool,
        get_total_impairments_tool,
        get_assets_in_segment_tool,          # not strictly needed, but allowed
        get_impairment_years_for_asset_tool, # also optional
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous budget
        verbosity_level=20,    # capture intermediate reasoning
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:
    """Load the system prompt, run the agent and save the answer + trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning / tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the model")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt (provided by the eval harness)
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs for the grader and for debugging
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
