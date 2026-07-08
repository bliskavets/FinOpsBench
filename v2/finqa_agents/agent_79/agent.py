import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency :  smolagents – the evaluation image is expected to
# provide this package.  We raise a clear error if it is missing so that
# users immediately understand why the script fails.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_year_id,
    lookup_metric_id,
    get_metric_value,
    compute_delta,
    compute_truncated_percentage,
    list_available_metrics,
    get_division_metric,
)

# ---------------------------------------------------------------------------
# Each callable is wrapped with ``@make_tool`` so the LLM can invoke it.  The
# **Google-style** docstrings include descriptions for *all* parameters so
# that smolagents can generate a JSON schema without complaining.
# ---------------------------------------------------------------------------

@make_tool
def lookup_year_id_tool(fiscal_year: int) -> int:
    """Return the internal surrogate key for a fiscal year.

    Args:
        fiscal_year (int): The calendar / fiscal year of interest (e.g. 2014).

    Returns:
        int: Surrogate key used inside the database to represent the year.
    """
    return lookup_year_id(fiscal_year)


@make_tool
def lookup_metric_id_tool(metric_name: str) -> int:
    """Return the internal surrogate key for a metric.

    Args:
        metric_name (str): Financial metric name such as ``"atoi"`` (case-insensitive).

    Returns:
        int: Surrogate key representing the metric in the database.
    """
    return lookup_metric_id(metric_name)


@make_tool
def get_metric_value_tool(year_id: int, metric_id: int) -> float:
    """Fetch the numeric value for a given (year, metric) pair.

    Args:
        year_id (int): Identifier obtained from :pyfunc:`lookup_year_id`.
        metric_id (int): Identifier obtained from :pyfunc:`lookup_metric_id`.

    Returns:
        float: The requested metric value expressed in millions of USD.
    """
    return get_metric_value(year_id, metric_id)


@make_tool
def compute_delta_tool(later: float, earlier: float) -> float:
    """Compute the arithmetic difference ``later − earlier``.

    Args:
        later (float): Value for the later period.
        earlier (float): Value for the earlier (base) period.

    Returns:
        float: Difference which may be positive or negative.
    """
    return compute_delta(later, earlier)


@make_tool
def compute_truncated_percentage_tool(delta: float, base: float) -> float:
    """Convert an absolute change into a percentage of the base value.

    The calculation truncates (does **not** round) to one decimal place.

    Args:
        delta (float): Absolute change – numerator.
        base (float): Base figure – denominator (must be non-zero).

    Returns:
        float: Percentage change truncated to one decimal (e.g. 7.79 → 7.7).
    """
    return compute_truncated_percentage(delta, base)

# ----------------------------- Decoy / distraction tools --------------------

@make_tool
def list_available_metrics_tool() -> List[str]:
    """List all financial metrics defined in the database (noise).

    Returns:
        List[str]: Alphabetically sorted metric names – mostly irrelevant.
    """
    return list_available_metrics()


@make_tool
def get_division_metric_tool(division_name: str, year: int, metric: str) -> float:
    """Return a division-level metric (not required for the target task).

    Args:
        division_name (str): Name of the division, e.g. ``"Aerospace"``.
        year (int): Fiscal year.
        metric (str): Metric name such as ``"sales"`` or ``"margin"``.

    Returns:
        float: Requested value from the noise table.
    """
    return get_division_metric(division_name, year, metric)

# ---------------------------------------------------------------------------
# Helper that builds the ToolCallingAgent.
# ---------------------------------------------------------------------------

def build_agent(model_name: str = "gpt-3.5-turbo-0613", *, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Factory that wires the tools and the OpenAI chat model into an agent."""

    tool_registry = [
        lookup_year_id_tool,
        lookup_metric_id_tool,
        get_metric_value_tool,
        compute_delta_tool,
        compute_truncated_percentage_tool,
        # – decoys
        list_available_metrics_tool,
        get_division_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main() -> None:
    """Execute the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for OpenAI (or compatible) provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent – result is a dataclass with `.output` and `.messages`
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 4️⃣  Persist outputs for the grading harness
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,  # conversation incl. tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
