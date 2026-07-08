import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools (augmented version) – **imports**
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_names,
    get_metric_id_by_name,
    get_period_id,
    get_cash_flow_value,
    calculate_percentage,
)

###############################################################################
# 🛠️  Thin wrappers around the real functions so that *smolagents* can
#      auto-generate JSON schemas for tool calling.  Every function **must**
#      contain a docstring describing its arguments – this is required by
#      smolagents.
###############################################################################


@_make_tool
def list_all_metric_names_tool() -> List[str]:
    """Return an alphabetically–sorted list of all metric names present.

    Returns:
        List[str]: Metric names such as ``[\"adjusted_consolidated\", \"non_tower\", ...]``.
    """

    return list_all_metric_names()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Translate *metric_name* into its internal numeric identifier.

    Args:
        metric_name (str): Human-readable metric name (e.g. ``"non_tower"``).

    Returns:
        int: Primary-key value in the ``metrics`` table.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def get_period_id_tool(months: int, period_end: str) -> int:
    """Return the identifier for a reporting period.

    Args:
        months (int): Duration of the period (3, 6, 9, 12, …).
        period_end (str): End date of the period in ISO format (``YYYY-MM-DD``).

    Returns:
        int: Primary-key value in the ``periods`` table.
    """

    return get_period_id(months, period_end)


@_make_tool
def get_cash_flow_value_tool(metric_id: int, period_id: int) -> int:
    """Fetch the cash-flow figure (in *thousands* of USD).

    Args:
        metric_id (int): Obtained via :pyfunc:`get_metric_id_by_name_tool`.
        period_id (int): Obtained via :pyfunc:`get_period_id_tool`.

    Returns:
        int: Signed cash-flow amount.
    """

    return get_cash_flow_value(metric_id, period_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimal_places: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part (float): Numerator.
        whole (float): Denominator.
        decimal_places (int, optional): Digits after the decimal point. Defaults to **1**.

    Returns:
        str: Formatted percentage string, e.g. ``"-3.7%"``.
    """

    return calculate_percentage(part, whole, decimal_places)


###############################################################################
# Helper – build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tools."""

    tools = [
        list_all_metric_names_tool,
        get_metric_id_by_name_tool,
        get_period_id_tool,
        get_cash_flow_value_tool,
        calculate_percentage_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=10,
        return_full_result=True,
    )


###############################################################################
# Utility for *safe* JSON serialisation of chat messages
###############################################################################

def _serialise_messages(messages: Any) -> Any:
    """Convert the *messages* object returned by smolagents into something that
    ``json.dumps`` can handle.  We fall back to ``str(msg)`` for any element
    that is not trivially serialisable.
    """

    # Common case: older versions may already return a list[str]
    if isinstance(messages, list):
        return [str(m) for m in messages]
    # Fallback – just stringify the whole object
    return str(messages)


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – imperative style for CLI scripts
    """Run the agent and write both the final answer *and* a verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the cash-flow analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # Newer smolagents returns an object with `.output` & `.messages`
    if hasattr(result, "output"):
        final_answer: str = str(result.output).strip()
        messages = getattr(result, "messages", [])
    else:  # very old versions may just return the answer as a string
        final_answer = str(result).strip()
        messages = []

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
