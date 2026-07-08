import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency -----------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent               # agent driver
    from smolagents.models import OpenAIModel              # LLM wrapper
    from smolagents.tools import tool as _make_tool        # decorator helper
except ImportError as exc:  # pragma: no cover – surfaces instantly in CI
    raise ImportError(
        "The `smolagents` package must be installed in the execution "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our public toolset) ------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_types,
    get_report_id,
    get_metric_by_report,
    get_metric_first_report,   # intentionally exposed as a distraction tool
    calculate_ratio,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Wrap helper functions as *tools* that the LLM can call ---------------------
# Each docstring **must** list argument descriptions for JSON-schema creation
# ---------------------------------------------------------------------------

@_make_tool
def list_available_report_types_tool(year: int) -> List[str]:
    """Return the distinct report types that exist for the provided *year*.

    Args:
        year (int): Fiscal year (e.g., ``2015``).

    Returns:
        List[str]: A list of report-type strings such as ``[\"audited\", \"proforma\"]``.
    """
    return list_available_report_types(year)


@_make_tool
def get_report_id_tool(year: int, report_type: str) -> int:
    """Return the internal identifier (``report_id``) for a report.

    Args:
        year (int): Fiscal year of interest (e.g., ``2015``).
        report_type (str): Type of the report (e.g., ``\"proforma\"``).

    Returns:
        int: The database primary-key ``report_id`` corresponding to the requested report.
    """
    return get_report_id(year, report_type)


@_make_tool
def get_metric_by_report_tool(report_id: int, metric_name: str) -> float:
    """Fetch a specific metric value for the given report.

    Args:
        report_id (int): Internal identifier obtained via :pyfunc:`get_report_id_tool`.
        metric_name (str): Name of the metric to retrieve (e.g., ``\"net_sales\"``).

    Returns:
        float: Numeric value of the requested metric.
    """
    return get_metric_by_report(report_id, metric_name)


@_make_tool
def get_metric_first_report_tool(year: int, metric_name: str) -> float:
    """Return *metric_name* from the chronologically-earliest report for *year*.

    This convenience helper may yield non-proforma (perturbed) figures and
    therefore acts as a potential distraction for an autonomous agent.

    Args:
        year (int): Fiscal year (e.g., ``2015``).
        metric_name (str): Name of the metric (e.g., ``\"net_sales\"``).

    Returns:
        float: Metric value sourced from the earliest report stored for the year.
    """
    return get_metric_first_report(year, metric_name)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute a simple ratio ``numerator / denominator``.

    Args:
        numerator (float): The value to be divided.
        denominator (float): The value to divide by (must be non-zero).

    Returns:
        float: Result of the division.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a decimal ratio as a percentage string.

    Args:
        value (float): Ratio expressed as a pure number (e.g., ``0.078`` for 7.8 %).
        decimals (int, optional): Number of decimal places in the output. Defaults to ``1``.

    Returns:
        str: Human-readable percentage like ``\"7.8%\"``.
    """
    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Helper – Build the ToolCallingAgent ---------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a ``smolagents.ToolCallingAgent``.

    Args:
        model_name (str): HuggingFace / OpenAI chat-model identifier.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Custom base URL for the provider.

    Returns:
        ToolCallingAgent: Configured agent ready to run with the system prompt.
    """

    tool_objects = [
        list_available_report_types_tool,
        get_report_id_tool,
        get_metric_by_report_tool,
        get_metric_first_report_tool,  # decoy tool
        calculate_ratio_tool,
        format_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,   # include tool traces in verbose payload
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility – make JSON-serialisable copies of arbitrary objects --------------
# ---------------------------------------------------------------------------

def _to_json_safe(obj):
    """Convert *obj* to something that ``json.dumps`` accepts (best effort)."""
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        return str(obj)


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 (imperative function name)
    parser = argparse.ArgumentParser(
        description="Run the financial-analysis agent with tool support."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom base URL to use for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist the *answer* ---------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist a *verbose* (JSON) trace ---------------------------------
    messages_raw = getattr(result, "messages", [])
    if isinstance(messages_raw, list):
        messages_serialisable = [_to_json_safe(m) for m in messages_raw]
    else:
        messages_serialisable = _to_json_safe(messages_raw)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
