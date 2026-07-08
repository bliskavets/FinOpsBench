import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
#  External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – evaluation runtime will include it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific helpers imported from our augmented tool file
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_ids_by_year_and_type,
    get_asset_valuation,
    get_asset_metric,
    list_asset_types_for_year,
    get_all_metrics_for_asset,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################


@make_tool
def list_asset_ids_by_year_and_type_tool(year: int, asset_type: str) -> List[int]:
    """Return IDs of assets for a given year and type.

    Args:
        year: Fiscal reporting year (e.g. ``2008``).
        asset_type: Descriptive asset-type string (e.g. ``"foreign_currency_net_assets"``).

    Returns:
        A list with the matching ``asset_id`` integers. The list can be empty if
        no match exists.
    """
    return list_asset_ids_by_year_and_type(year, asset_type)


@make_tool
def get_asset_valuation_tool(asset_id: int) -> float:
    """Return the valuation, in **millions of USD**, for a single asset.

    Args:
        asset_id: Primary-key identifier of the asset whose valuation is needed.

    Returns:
        Valuation in millions of U.S. dollars.
    """
    return float(get_asset_valuation(asset_id))


@make_tool
def get_asset_metric_tool(asset_id: int, metric_name: str) -> float:
    """Return the numeric value of a metric attached to an asset.

    Args:
        asset_id: Identifier of the asset.
        metric_name: Name of the metric, e.g. ``"percentage_of_total"``.

    Returns:
        The metric value as ``float``.
    """
    return float(get_asset_metric(asset_id, metric_name))


# ----------------------------- supplementary ------------------------------ #

@make_tool
def list_asset_types_for_year_tool(year: int) -> List[str]:
    """List distinct ``asset_type`` strings recorded for a specific year.

    Args:
        year: Fiscal year of interest.

    Returns:
        A list of asset-type strings (may be empty).
    """
    return list_asset_types_for_year(year)


@make_tool
def get_all_metrics_for_asset_tool(asset_id: int) -> Dict[str, float]:
    """Return *all* metric name/value pairs for an asset (exploratory helper).

    Args:
        asset_id: The asset identifier.

    Returns:
        A dict mapping metric names to float values.
    """
    return get_all_metrics_for_asset(asset_id)

###############################################################################
#                              Agent factory                                  #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ``ToolCallingAgent`` wired to our finance-domain tools."""

    tools = [
        list_asset_ids_by_year_and_type_tool,
        get_asset_valuation_tool,
        get_asset_metric_tool,
        # exploratory / distractor tools
        list_asset_types_for_year_tool,
        get_all_metrics_for_asset_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
#                                   CLI                                       #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the foreign-currency net-asset QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-usage history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "answer": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
