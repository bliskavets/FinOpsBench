import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict  # noqa: F401

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)                       
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_name,
    list_available_metrics,
    fetch_metric_value,
    compute_straight_line_amortization_percentage,
    get_category_basic_info,
    get_tangible_asset_depreciation_rate,
)

###############################################################################
# Tool wrappers – expose helpers to the LLM via *smolagents*                 #
###############################################################################

@_make_tool
def get_category_id_by_name_tool(display_name: str) -> int:
    """Return the internal numeric *category_id* for an intangible-asset class.

    Args:
        display_name: Human-readable asset-class name (e.g. "purchased technology").

    Returns:
        The integer identifier used inside the database.
    """
    return get_category_id_by_name(display_name)


@_make_tool
def list_available_metrics_tool(category_id: int) -> List[str]:  # noqa: D401
    """List all metric names stored for the supplied *category_id*.

    Args:
        category_id: Identifier previously obtained via
            ``get_category_id_by_name_tool``.

    Returns:
        A list of metric-name strings (e.g. "weighted_average_useful_life_years").
    """
    return list_available_metrics(category_id)


@_make_tool
def fetch_metric_value_tool(
    category_id: int,
    metric_name: str,
    fiscal_year: Optional[int] = None,
) -> float:
    """Fetch a numeric metric value for a given category / metric combination.

    Args:
        category_id: Identifier obtained from ``get_category_id_by_name_tool``.
        metric_name: Metric key such as ``"weighted_average_useful_life_years"``.
        fiscal_year: Optional fiscal year.  If omitted, the latest year is used.

    Returns:
        The metric value as a ``float``.
    """
    return fetch_metric_value(category_id, metric_name, fiscal_year)


@_make_tool
def compute_straight_line_amortization_percentage_tool(useful_life_years: float) -> str:  # noqa: E501
    """Convert *useful_life_years* into the average annual amortisation %.

    Args:
        useful_life_years: The asset's useful life expressed in years.

    Returns:
        Percentage string rounded to one decimal place with a trailing ``%``,
        e.g. ``"16.7%"``.
    """
    return compute_straight_line_amortization_percentage(useful_life_years)


# ---------------------------------------------------------------------------
# Distractor / non-essential tools                                           
# ---------------------------------------------------------------------------

@_make_tool
def get_category_basic_info_tool(category_id: int) -> Dict[str, str]:  # noqa: D401
    """Return basic descriptive columns for a category id.

    Args:
        category_id: Internal identifier of the intangible-asset category.

    Returns:
        Dict containing ``display_name``, ``category_code`` and ``asset_family``.
    """
    return get_category_basic_info(category_id)


@_make_tool
def get_tangible_asset_depreciation_rate_tool(asset_type: str) -> str:  # noqa: D401
    """Straight-line depreciation rate for a tangible asset (red herring).

    Args:
        asset_type: Tangible asset class such as ``"machinery"`` or ``"buildings"``.

    Returns:
        Depreciation rate formatted as a percentage string, e.g. ``"12.5%"``.
    """
    return get_tangible_asset_depreciation_rate(asset_type)

###############################################################################
# Helper to construct the agent                                              
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Return a *ToolCallingAgent* wired to all defined tools."""

    tool_objs: List[Tool] = [
        get_category_id_by_name_tool,
        list_available_metrics_tool,
        fetch_metric_value_tool,
        compute_straight_line_amortization_percentage_tool,
        # Distractors
        get_category_basic_info_tool,
        get_tangible_asset_depreciation_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                            
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent (synthetic environment).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File path where ONLY the agent's final answer is saved.")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file for verbose reasoning transcript.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / HF chat-model identifier.")
    parser.add_argument("--api_key", default=None, help="API key for the selected model provider.")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the API endpoint.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & obtain answer
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    full_result = agent.run(system_prompt)
    final_answer: str = full_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": str(full_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
