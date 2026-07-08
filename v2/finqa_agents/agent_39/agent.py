import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (provided in evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    get_opening_balance,
    list_adjustments,
    total_adjustments,
    compute_closing_balance,
    calc_percentage_change,
    random_metric_year_close,
)

###############################################################################
# Wrap each helper with @make_tool so the LLM can call it.  ───────────────────
###############################################################################


@make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Resolve *metric_name* to its internal numeric id.

    Args:
        metric_name: Name of the metric (case-insensitive), for example
            "goodwill".

    Returns:
        The primary-key id of the requested metric.
    """
    return get_metric_id(metric_name)


@make_tool
def get_opening_balance_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Fetch the opening balance for *metric_name* in *fiscal_year*.

    Args:
        metric_name: Metric whose opening balance is required.
        fiscal_year: Fiscal year (e.g. 2015).

    Returns:
        Opening balance expressed in whole US dollars.
    """
    return get_opening_balance(metric_name, fiscal_year)


@make_tool
def list_adjustments_tool(metric_name: str, fiscal_year: int) -> List[int]:  # noqa: D401
    """List individual adjustment amounts for *metric_name* / *fiscal_year*.

    Args:
        metric_name: Metric name (e.g. "goodwill").
        fiscal_year: Fiscal year of interest.

    Returns:
        A list with each adjustment amount (positive or negative).
    """
    return list_adjustments(metric_name, fiscal_year)


@make_tool
def total_adjustments_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the net sum of all adjustments for *metric_name* / *fiscal_year*.

    Args:
        metric_name: Metric name.
        fiscal_year: Fiscal year.

    Returns:
        Signed integer – total of all adjustments.
    """
    return total_adjustments(metric_name, fiscal_year)


@make_tool
def compute_closing_balance_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Compute closing balance = opening + total adjustments.

    Args:
        metric_name: Metric name.
        fiscal_year: Fiscal year.

    Returns:
        Closing balance expressed in whole US dollars.
    """
    return compute_closing_balance(metric_name, fiscal_year)


@make_tool
def calc_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: New value to compare against *old_value*.

    Returns:
        Percentage change (positive for increase, negative for decrease).
    """
    return calc_percentage_change(old_value, new_value)


@make_tool
def random_metric_year_close_tool(fiscal_year: int) -> int:  # noqa: D401
    """Closing balance of a random non-goodwill metric (decoy).

    Args:
        fiscal_year: Fiscal year.

    Returns:
        Closing balance for a random distracting metric.
    """
    return random_metric_year_close(fiscal_year)


TOOLS = [
    get_metric_id_tool,
    get_opening_balance_tool,
    list_adjustments_tool,
    total_adjustments_tool,
    compute_closing_balance_tool,
    calc_percentage_change_tool,
    random_metric_year_close_tool,
]

# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance tools."""

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=12,
        return_full_result=True,
        verbosity_level=0,  # keep logs minimal for automated grading
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist its answer + lightweight trace."""

    parser = argparse.ArgumentParser(description="Run LLM agent for goodwill % change question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model API (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full run log")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    final_answer = result.output.strip()
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist minimal verbose trace (messages and tool calls as strings)
    verbose_payload = {
        "answer": final_answer,
        "messages": str(getattr(result, "messages", "")),
        "tool_calls": str(getattr(result, "tool_calls", "")),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
