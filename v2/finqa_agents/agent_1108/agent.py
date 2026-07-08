import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_available_metrics,
    get_year_id,
    get_metric_id,
    get_metric_description,
    get_metric_value,
    get_quarterly_values,
    calculate_percentage_decrease,
    fetch_metric_amount,
)

###############################################################################
# Glue layer – expose every domain function to the LLM via a thin wrapper.   #
###############################################################################


@_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the database.

    Returns:
        List[int]: Sorted list like ``[2014, 2015, 2016]``.
    """

    return list_available_years()


@_tool
def list_available_metrics_tool() -> List[str]:
    """Return the canonical names of all metrics stored in the database.

    Returns:
        List[str]: e.g. ``["net_revenue", "net_income", ...]``.
    """

    return list_available_metrics()


@_tool
def get_year_id_tool(fiscal_year: int) -> int:
    """Convert a fiscal year (e.g., 2017) into the internal DB identifier.

    Args:
        fiscal_year (int): Year like ``2017``.
    Returns:
        int: Surrogate primary-key for *fiscal_year*.
    """

    return get_year_id(fiscal_year)


@_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Convert a metric name (e.g., "net_revenue") into the internal ID.

    Args:
        metric_name (str): Canonical metric name.
    Returns:
        int: Surrogate primary-key for *metric_name*.
    """

    return get_metric_id(metric_name)


@_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Return the human-readable description of a financial metric.

    Args:
        metric_name (str): Canonical metric name.
    Returns:
        str: Description text.
    """

    return get_metric_description(metric_name)


@_tool
def get_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Retrieve the numeric amount for a (year, metric) pair.

    Args:
        year_id (int): Year surrogate key.
        metric_id (int): Metric surrogate key.
    Returns:
        float: Monetary amount stored in the DB.
    """

    return get_metric_value(year_id, metric_id)


@_tool
def get_quarterly_values_tool(year_id: int, metric_id: int) -> List[float]:
    """Return the four quarterly amounts for a (year, metric) pair.

    Primarily a distraction – not required for the optimal plan.

    Args:
        year_id (int): Year surrogate key.
        metric_id (int): Metric surrogate key.
    Returns:
        List[float]: Four floats representing Q1-Q4 values.
    """

    return get_quarterly_values(year_id, metric_id)


@_tool
def calculate_percentage_decrease_tool(old_value: float, new_value: float, decimals: int = 1) -> float:
    """Compute the percentage *decrease* from *old_value* to *new_value*.

    Args:
        old_value (float): Starting numeric value.
        new_value (float): Ending numeric value.
        decimals (int, optional): Decimal places. Defaults to ``1``.
    Returns:
        float: Percentage decrease rounded to the requested precision.
    """

    return calculate_percentage_decrease(old_value, new_value, decimals)


@_tool
def fetch_metric_amount_tool(fiscal_year: int, metric_name: str) -> float:
    """Convenience wrapper resolving IDs interneally and returning the amount.

    Args:
        fiscal_year (int): Year like ``2016``.
        metric_name (str): Canonical metric name.
    Returns:
        float: Monetary amount.
    """

    return fetch_metric_amount(fiscal_year, metric_name)


###############################################################################
# Helper – build ToolCallingAgent                                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to all domain tools."""

    all_tools = [
        list_available_years_tool,
        list_available_metrics_tool,
        get_year_id_tool,
        get_metric_id_tool,
        get_metric_description_tool,
        get_metric_value_tool,
        get_quarterly_values_tool,
        calculate_percentage_decrease_tool,
        fetch_metric_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=all_tools,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI wrapper – executes the agent and stores outputs                         #
###############################################################################

def _serialise_messages(msgs: List[Any]) -> List[Dict[str, Any]]:
    """Convert ChatMessage (or other) objects into plain serialisable dicts."""

    serialised: List[Dict[str, Any]] = []
    for m in msgs:
        # The exact attribute names may vary; fall back to ``str(m)`` for safety.
        try:
            serialised.append({
                "role": getattr(m, "role", None),
                "name": getattr(m, "name", None),
                "content": getattr(m, "content", str(m)),
            })
        except Exception:  # pragma: no cover – never crash serialisation
            serialised.append({"repr": repr(m)})
    return serialised


def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the LLM agent on the financial-analysis task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to write the full reasoning / tool-call trace (JSON)",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional alternative OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (fix: make JSON-serialisable)
    final_answer: str = agent_result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": _serialise_messages(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()