import argparse
import json
import os
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# External dependency :  smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – the evaluation harness provides it
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our *augmented* toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    resolve_segment_name,
    get_segment_id,
    list_available_metrics,
    list_years_for_metric,
    get_financial_metric_value,
    get_currency_description,  # ‑- decoy
)

###############################################################################
# Wrap each python helper as a *smolagents* Tool.  IMPORTANT: the decorator   #
# requires that EVERY **parameter** appearing in the signature is documented  #
# in the docstring (under an "Args:" block).                                  #
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all canonical business-segment names.

    Returns:
        A list of canonical segment names sorted alphabetically.
    """
    return list_segments()


@_make_tool
def resolve_segment_name_tool(name_or_alias: str) -> Optional[str]:
    """Resolve any segment reference to its canonical name.

    Args:
        name_or_alias: Either the *canonical* name (e.g. "Home and Networks Mobility")
            or a recognised *alias* (e.g. "HN Mobility").

    Returns:
        The canonical segment name, or ``None`` if the input cannot be resolved.
    """
    return resolve_segment_name(name_or_alias)


@_make_tool
def get_segment_id_tool(canonical_name: str) -> Optional[int]:
    """Return the numeric identifier (segment_id) for a canonical segment.

    Args:
        canonical_name: The official segment name (case-insensitive).

    Returns:
        The integer primary-key of the segment, or ``None`` if not found.
    """
    return get_segment_id(canonical_name)


@_make_tool
def list_available_metrics_tool(segment_id: int) -> List[str]:
    """List all metric labels recorded for a segment.

    Args:
        segment_id: The *segment_id* returned by :pyfunc:`get_segment_id_tool`.

    Returns:
        A list of metric identifiers such as ``["net_sales", "opex", ...]``.
    """
    return list_available_metrics(segment_id)


@_make_tool
def list_years_for_metric_tool(segment_id: int, metric: str) -> List[int]:
    """Return the fiscal years that contain data for a given (segment, metric).

    Args:
        segment_id: Numeric identifier of the business segment.
        metric:     Metric label (e.g. "net_sales").

    Returns:
        Sorted list of four-digit fiscal years (e.g. ``[2006, 2007, 2008]``).
    """
    return list_years_for_metric(segment_id, metric)


@_make_tool
def get_financial_metric_value_tool(segment_id: int, metric: str, year: int) -> Optional[Union[int, float]]:
    """Retrieve a numeric metric value for a segment in a specific year.

    Args:
        segment_id: Numeric identifier of the segment.
        metric:     Metric label to fetch (e.g. "net_sales").
        year:       Four-digit fiscal year.

    Returns:
        The metric value (int / float) in *millions* of USD, or ``None`` if absent.
    """
    return get_financial_metric_value(segment_id, metric, year)


###############################################################################
# Supplemental / distraction tool – NOT required for the correct reasoning   #
###############################################################################


@_make_tool
def get_currency_description_tool(code: str) -> Optional[str]:
    """Return the long English description of a currency code.

    Args:
        code: ISO currency code (e.g. "USD").

    Returns:
        Long description of the currency (e.g. "United States Dollar") or ``None``.
    """
    return get_currency_description(code)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent                                         
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the agent wired to all declared tools."""

    tool_objects = [
        list_segments_tool,
        resolve_segment_name_tool,
        get_segment_id_tool,
        list_available_metrics_tool,
        list_years_for_metric_tool,
        get_financial_metric_value_tool,
        get_currency_description_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # produce rich trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point                                                             
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key (optional if env var set)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt --------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": run_result.output.strip(),
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
