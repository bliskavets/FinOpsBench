import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives coming from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    fetch_region_metadata,
    fetch_period_info,
    fetch_total_benefit,
    fetch_yearly_breakdown,
    fetch_asset_allocations,
)

###############################################################################
# ⬇⬇  Tool wrappers exposed to the LLM agent  ⬇⬇                              #
###############################################################################


@_tool
def list_available_regions_tool() -> List[str]:
    """Return the names of all geographic regions represented in the database."""

    return list_available_regions()


@_tool
def fetch_region_metadata_tool(region_name: str) -> Dict[str, str]:
    """Return metadata for the requested region.

    Args:
        region_name: The region name exactly as stored in the database (e.g. "u.s.").

    Returns:
        A dictionary with keys ``id``, ``name`` and ``code``.
    """

    return fetch_region_metadata(region_name)


@_tool
def fetch_period_info_tool(period_label: str) -> Dict[str, str]:
    """Translate a period label into internal identifiers and year bounds.

    Args:
        period_label: Human-readable label such as "2024-2028".

    Returns:
        A dictionary with keys ``id``, ``start_year`` and ``end_year``.
    """

    return fetch_period_info(period_label)


@_tool
def fetch_total_benefit_tool(region_id: int, period_id: int) -> float:
    """Return the total benefit-payment amount for a region / period pair.

    Args:
        region_id: Numeric identifier of the region (obtained from metadata).
        period_id: Numeric identifier of the period (obtained from period info).

    Returns:
        Total benefit payments expressed as a floating-point number.
    """

    return fetch_total_benefit(region_id, period_id)


# ----------------------------- auxiliary / decoy ----------------------------


@_tool
def fetch_yearly_breakdown_tool(region_name: str, start_year: int, end_year: int) -> List[Tuple[int, float]]:
    """Return (year, amount) tuples for the selected region and span.

    Args:
        region_name: Region name (e.g. "u.s.").
        start_year: First fiscal year of interest (inclusive).
        end_year: Last fiscal year of interest (inclusive).

    Returns:
        A list of ``(year, amount)`` tuples ordered by year.
    """

    return fetch_yearly_breakdown(region_name, start_year, end_year)


@_tool
def fetch_asset_allocations_tool(region_name: str) -> List[Tuple[str, float]]:
    """Return asset-allocation percentages for the given region (distraction).

    Args:
        region_name: Region name (e.g. "u.s.").

    Returns:
        A list of ``(asset_type, allocation_pct)`` tuples.
    """

    return fetch_asset_allocations(region_name)


###############################################################################
# Agent construction helper                                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all published tools."""

    tool_objects = [
        list_available_regions_tool,
        fetch_region_metadata_tool,
        fetch_period_info_tool,
        fetch_total_benefit_tool,
        fetch_yearly_breakdown_tool,
        fetch_asset_allocations_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main():  # noqa: D401
    """Run the agent on the supplied system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the pension-benefit QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text("utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()