import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – only happens locally
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents` before execution.\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented earlier in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    get_region_id,
    get_year_id,
    get_production_metric_value,
    subtract,
    list_available_metrics,
    list_available_regions,
    list_available_years,
)

###############################################################################
# Tool wrappers – these are the ONLY interfaces visible to the language model
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal identifier for a production metric.

    Args:
        metric_name: Human-readable name of the metric (e.g., "sour_pct").

    Returns:
        Surrogate key used in the data warehouse for the requested metric.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the internal identifier for a geographic region.

    Args:
        region_name: Region label such as "US" or "Canada".

    Returns:
        Surrogate key for the requested region.
    """
    return get_region_id(region_name)


@_make_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Convert a calendar year to the warehouse surrogate key.

    Args:
        fiscal_year: Four-digit calendar year (e.g., 2012).

    Returns:
        Surrogate key representing the given fiscal year.
    """
    return get_year_id(fiscal_year)


@_make_tool
def get_production_metric_value_tool(year_id: int, metric_id: int, region_id: int) -> int:
    """Retrieve a value from *production_metric_val* fact table.

    Args:
        year_id: Surrogate key for the fiscal year (use ``get_year_id``).
        metric_id: Surrogate key for the metric (use ``get_metric_id``).
        region_id: Surrogate key for the region (use ``get_region_id``).

    Returns:
        Stored integer value associated with the (year, metric, region) triple.
    """
    return get_production_metric_value(year_id, metric_id, region_id)


@_make_tool
def subtract_tool(minuend: int, subtrahend: int) -> int:
    """Return ``minuend − subtrahend``.

    Args:
        minuend: Value to subtract **from**.
        subtrahend: Value that will be subtracted.

    Returns:
        Arithmetic difference of the two integers.
    """
    return subtract(minuend, subtrahend)


# ----------------------------- Discovery helpers ---------------------------

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """List all production metric names present in the warehouse.

    Returns:
        A list of metric names.
    """
    return list_available_metrics()


@_make_tool
def list_available_regions_tool() -> List[str]:
    """List all geographic region names present in the warehouse.

    Returns:
        A list of region names.
    """
    return list_available_regions()


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years available in the warehouse.

    Returns:
        A list of fiscal years sorted in ascending order.
    """
    return list_available_years()


###############################################################################
# Utility to instantiate the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our tools."""

    tool_objects = [
        get_metric_id_tool,
        get_region_id_tool,
        get_year_id_tool,
        get_production_metric_value_tool,
        subtract_tool,
        # discovery helpers (noise)
        list_available_metrics_tool,
        list_available_regions_tool,
        list_available_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous step budget
        verbosity_level=20,  # capture intermediate calls for debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM-powered agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional).")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Create & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for the evaluation harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Save verbose trace (messages & tool calls) for debugging
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "answer": final_answer,
                "messages": [
                    m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
