import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# External library: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment must provide it
    raise ImportError(
        "The 'smolagents' package is required to run the agent but is not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific raw helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_regions,
    list_available_metrics,
    get_region_id,
    get_metric_id,
    get_value_by_ids,
    get_values_for_metric,
    compute_growth_rate,
    get_avg_long_duration_advances,
    get_random_metric_value,
)

# ===========================================================================
# TOOL WRAPPERS (each function below is exposed to the LLM)
# ===========================================================================

@_make_tool
def list_available_regions_tool() -> List[str]:
    """Return all region codes present in the finance database.

    Returns:
        List[str]: A list of region codes such as ``["APAC", "EU", "TOTAL", "US"]``.
    """
    return list_available_regions()


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names defined in the finance database.

    Returns:
        List[str]: Metric names like ``["avg_short_duration_advances", ...]``.
    """
    return list_available_metrics()


@_make_tool
def get_region_id_tool(region_code: str) -> int:
    """Translate a *region code* to its internal numeric identifier.

    Args:
        region_code (str): Human-readable code such as ``"TOTAL"`` or ``"US"``.

    Returns:
        int: Internal surrogate key for the region (used in joins).
    """
    return get_region_id(region_code)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* to its internal numeric identifier.

    Args:
        metric_name (str): Name like ``"avg_short_duration_advances"``.

    Returns:
        int: Internal surrogate key for the metric.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_value_by_ids_tool(metric_id: int, region_id: int, year: int) -> float:
    """Fetch the numeric value (in millions) for the given composite key.

    Args:
        metric_id (int): Internal ID of the metric (see ``get_metric_id_tool``).
        region_id (int): Internal ID of the region (see ``get_region_id_tool``).
        year (int): Calendar year of interest, e.g., ``2013``.

    Returns:
        float: The requested figure expressed in millions of USD.
    """
    return get_value_by_ids(metric_id, region_id, year)


@_make_tool
def get_values_for_metric_tool(metric_name: str, region_code: str) -> Dict[int, float]:
    """Return a mapping ``{year: value}`` for the specified metric & region.

    Args:
        metric_name (str): Metric to query, e.g., ``"avg_short_duration_advances"``.
        region_code (str): Region to query, e.g., ``"TOTAL"``.

    Returns:
        Dict[int, float]: Dictionary where keys are years and values are the metric
        amounts (in millions) for each year.
    """
    return get_values_for_metric(metric_name, region_code)


@_make_tool
def compute_growth_rate_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage growth from *start_value* to *end_value*.

    Args:
        start_value (float): Initial numeric value.
        end_value (float): Final numeric value.

    Returns:
        float: Growth expressed as a percentage point value (e.g., ``11.4`` means 11.4%).
    """
    return compute_growth_rate(start_value, end_value)

# --------------------------- Distractor tools ------------------------------

@_make_tool
def get_avg_long_duration_advances_tool(year: int, region_code: str = "TOTAL") -> float:
    """Return *long-duration* advances – **not required for the main task**.

    Args:
        year (int): Calendar year.
        region_code (str, optional): Region code. Defaults to ``"TOTAL"``.

    Returns:
        float: Long-duration advance amount in millions of USD.
    """
    return get_avg_long_duration_advances(year, region_code)


@_make_tool
def get_random_metric_value_tool(year: int) -> Tuple[str, float]:
    """Return a random metric name and its TOTAL value for the given year.

    Args:
        year (int): Calendar year.

    Returns:
        Tuple[str, float]: A pair of (metric_name, value_in_millions).
    """
    return get_random_metric_value(year)

# ===========================================================================
# AGENT FACTORY
# ===========================================================================

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Construct and return a smolagents ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name (str): Chat model identifier (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key, if required by the provider.
        api_base (Optional[str]): Alternate base URL for the provider.

    Returns:
        ToolCallingAgent: Configured agent ready to be run with a system prompt.
    """

    tool_objects = [
        list_available_regions_tool,
        list_available_metrics_tool,
        get_region_id_tool,
        get_metric_id_tool,
        get_value_by_ids_tool,
        get_values_for_metric_tool,
        compute_growth_rate_tool,
        # Distractors
        get_avg_long_duration_advances_tool,
        get_random_metric_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

# ===========================================================================
# CLI ENTRY-POINT
# ===========================================================================

def main() -> None:
    """Run the LLM agent on the provided system prompt and save results."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final answer*")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # "result" is a ``ToolCallingAgentResult`` – safeguard in case a plain string is returned
    if hasattr(result, "output"):
        final_answer = str(result.output).strip()
        verbose_payload = {
            "answer": final_answer,
            "messages": [
                m.model_dump(mode="json") if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
                for m in getattr(result, "messages", [])
            ],
        }
    else:  # pragma: no cover – fallback
        final_answer = str(result).strip()
        verbose_payload = {"answer": final_answer, "messages": []}

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()