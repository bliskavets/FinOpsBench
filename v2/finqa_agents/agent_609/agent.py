import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – eval harness bundles the dep
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it with\n"
        "    pip install smolagents\n"
        "before launching the agent."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    get_metric_id_by_name,
    list_reporting_bases,
    get_metric_value,
    compute_difference,
    format_as_percentage,
    fetch_yearly_summary,
    get_random_metric_sample,
)

# ---------------------------------------------------------------------------
# Wrapped tools (must have well-formed docstrings so that *smolagents* can
# auto-generate the JSON schemas required for tool calling).
# ---------------------------------------------------------------------------


@_make_tool
def list_all_metrics_tool() -> List[str]:  # noqa: D401
    """Return the names of *all* metrics in the database."""

    return list_all_metrics()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:  # noqa: D401, E501
    """Resolve the internal metric identifier for a human-readable *metric_name*.

    Args:
        metric_name: The descriptive name used in financial statements,
            for example ``"Effective Tax Rate"``.

    Returns:
        The integer primary-key used by the database for this metric.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def list_reporting_bases_tool() -> List[str]:  # noqa: D401
    """List all reporting-basis codes (e.g. ``GAAP``, ``AS_ADJ``)."""

    return list_reporting_bases()


@_make_tool
def get_metric_value_tool(year: int, metric_id: int, basis_code: str = "GAAP") -> float:  # noqa: E501
    """Retrieve the numeric value for a specific (year, metric, basis) tuple.

    Args:
        year: Fiscal year of interest, e.g. ``2016``.
        metric_id: The internal identifier returned by
            :pyfunc:`get_metric_id_by_name_tool`.
        basis_code: Short code for the reporting basis. Defaults to ``"GAAP"``.

    Returns:
        The numeric value stored in the database.
    """

    return get_metric_value(year, metric_id, basis_code)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float, decimals: int = 2) -> float:  # noqa: E501
    """Compute ``new_value − old_value`` and round the result.

    Args:
        new_value: The value for the most recent period.
        old_value: The value for the prior period.
        decimals: Number of decimal places for rounding. Default is ``2``.

    Returns:
        The rounded numeric difference.
    """

    return compute_difference(new_value, old_value, decimals)


@_make_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format *value* as a fixed-precision percentage string.

    Args:
        value: Numeric value to format, e.g. ``1.732``.
        decimals: Number of digits after the decimal point (default ``1``).

    Returns:
        A string such as ``"1.7%"``.
    """

    return format_as_percentage(value, decimals)


# ---------------------- Supplementary / distraction tools -------------------


@_make_tool
def fetch_yearly_summary_tool(year: int, basis_code: str = "GAAP") -> Dict[str, float]:  # noqa: E501
    """Return an entire mapping of {metric_name: value} for a fiscal year.

    Args:
        year: Fiscal year to inspect.
        basis_code: Reporting basis (default ``GAAP``).

    Returns:
        A dictionary keyed by metric names with numeric values as entries.
    """

    return fetch_yearly_summary(year, basis_code)


@_make_tool
def get_random_metric_sample_tool(k: int = 3) -> List[str]:  # noqa: D401
    """Return *k* random metric names – purely for exploration.

    Args:
        k: How many random metric names to return (default ``3``).

    Returns:
        A list of metric names chosen at random.
    """

    return get_random_metric_sample(k)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    max_steps: int = 12,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tool set."""

    tools = [
        list_all_metrics_tool,
        get_metric_id_by_name_tool,
        list_reporting_bases_tool,
        get_metric_value_tool,
        compute_difference_tool,
        format_as_percentage_tool,
        fetch_yearly_summary_tool,  # optional helper
        get_random_metric_sample_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=max_steps,
        verbosity_level=1,  # concise console output; full trace stored to JSON
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# JSON serialisation helper
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:
    """Convert *smolagents* ChatMessages to plain dictionaries for JSON dump."""

    out: List[Dict[str, Any]] = []
    for m in messages:
        if hasattr(m, "to_dict"):
            out.append(m.to_dict())  # type: ignore[arg-type]
        else:  # Fallback for older message objects
            out.append({"role": getattr(m, "role", "unknown"), "content": str(m)})
    return out


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both its answer and verbose reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt txt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model (optional)")

    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build the agent
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # 3️⃣  Execute the agent
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 4️⃣  Serialise the full chat trace
    trace_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise_messages(result.messages),
    }

    # 5️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()