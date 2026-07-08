import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# Third-party dependency (available in evaluation environment)
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    list_financial_metrics,
    get_segment_id as _get_segment_id,
    get_metric_id as _get_metric_id,
    list_years_for_segment_metric as _list_years_for_segment_metric,
    get_segment_metric_value as _get_segment_metric_value,
    get_industrial_packaging_sales as _get_industrial_packaging_sales,
    get_forest_products_assets as _get_forest_products_assets,
    get_random_segment_operating_profit as _get_random_segment_operating_profit,
)

# ---------------------------------------------------------------------------
# Wrapper functions with fully-specified docstrings ➜ converted into Tool objs
# ---------------------------------------------------------------------------

@_make_tool
def get_segment_id(segment_name: str) -> Optional[int]:
    """Return the internal surrogate-key ID for a business segment.

    Args:
        segment_name: Human-readable name of the segment (e.g. "Industrial Packaging").

    Returns:
        Integer segment ID if the name exists; otherwise ``None``.
    """
    return _get_segment_id(segment_name)


@_make_tool
def get_metric_id(metric_name: str) -> Optional[int]:
    """Return the internal surrogate-key ID for a financial metric.

    Args:
        metric_name: Name of the metric (e.g. "sales", "operating_profit").

    Returns:
        Integer metric ID if the name exists; otherwise ``None``.
    """
    return _get_metric_id(metric_name)


@_make_tool
def list_years_for_segment_metric(segment_id: int, metric_id: int) -> List[int]:
    """List all fiscal years that contain data for the specified segment/metric.

    Args:
        segment_id: Surrogate-key ID for the segment (see ``get_segment_id``).
        metric_id:  Surrogate-key ID for the metric  (see ``get_metric_id``).

    Returns:
        A list of integer years (e.g. ``[2007, 2008, 2009]``).
    """
    return _list_years_for_segment_metric(segment_id, metric_id)


@_make_tool
def get_segment_metric_value(segment_id: int, metric_id: int, year: int) -> Optional[int]:
    """Retrieve the numeric value (USD millions) for a given triple.

    Args:
        segment_id: Surrogate-key ID of the business segment.
        metric_id:  Surrogate-key ID of the financial metric.
        year:       Calendar year of interest (e.g. 2008).

    Returns:
        The corresponding value in USD millions, or ``None`` if missing.
    """
    return _get_segment_metric_value(segment_id, metric_id, year)


@_make_tool
def get_industrial_packaging_sales(year: int) -> Optional[int]:
    """Convenience helper – return Industrial Packaging *sales* for ``year``.

    Args:
        year: Fiscal year (e.g. 2008).

    Returns:
        Net sales in USD millions, or ``None`` if not available.
    """
    return _get_industrial_packaging_sales(year)

# -------------------- Distractor wrappers ----------------------------------

@_make_tool
def get_forest_products_assets(year: int) -> Optional[int]:
    """Return Forest Products *assets* for the specified year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Asset value in USD millions, or ``None``.
    """
    return _get_forest_products_assets(year)


@_make_tool
def get_random_segment_operating_profit(year: int) -> Optional[int]:
    """Return the operating profit of a random segment (noise / distractor).

    Args:
        year: Fiscal year.

    Returns:
        Operating profit in USD millions, or ``None``.
    """
    return _get_random_segment_operating_profit(year)

# List-returning tools that already had compliant docstrings can be wrapped
# directly without additional shims.
list_segments_tool = _make_tool(list_segments)
list_financial_metrics_tool = _make_tool(list_financial_metrics)

# ---------------------------------------------------------------------------
# Assemble tool collections
# ---------------------------------------------------------------------------
PRIMARY_TOOLS = [
    list_segments_tool,
    list_financial_metrics_tool,
    get_segment_id,
    get_metric_id,
    list_years_for_segment_metric,
    get_segment_metric_value,
    get_industrial_packaging_sales,
]

DISTRACTOR_TOOLS = [
    get_forest_products_assets,
    get_random_segment_operating_profit,
]

ALL_TOOLS = PRIMARY_TOOLS + DISTRACTOR_TOOLS

# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to OpenAI (or compatible) backend."""

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=llm,
        max_steps=10,        # more than enough for the 3-hop optimal chain
        verbosity_level=1,   # concise stderr/stdout
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Industrial-Packaging QA agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult because return_full_result=True

    final_answer = str(result.output).strip()
    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }

    # 3️⃣  Persist artefacts
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
