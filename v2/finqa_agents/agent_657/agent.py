import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# 3rd-party dependency (expected to exist in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided by eval harness
    raise ImportError(
        "The `smolagents` package is required for `agent.py` to run. "
        "Install it with `pip install smolagents`. Original error: " + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific logic (built atop our augmented DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_metric_alias,
    get_metric_value,
    calculate_percentage_change,
    list_metrics_by_category,
    get_commentary_for_year,
)

###############################################################################
# Tool wrappers – every parameter MUST be documented for JSON-schema creation #
###############################################################################

@make_tool
def resolve_metric_alias_tool(alias: str) -> Dict[str, Union[int, str]]:
    """Resolve a metric *alias* to its canonical information.

    Args:
        alias: Human-readable alias such as "DSO" (case-insensitive).

    Returns:
        A mapping with two keys:
            • ``metric_id`` – internal integer identifier.
            • ``official_name`` – the canonical metric name.
    """

    return resolve_metric_alias(alias)


@make_tool
def get_metric_value_tool(metric_id: int, fiscal_year: int) -> float:
    """Fetch the numeric value for a given metric/year.

    Args:
        metric_id: Internal identifier of the metric (obtained via
            ``resolve_metric_alias_tool``).
        fiscal_year: Four-digit fiscal year (e.g., 2015).

    Returns:
        The numeric value stored in the database for the specified
        (metric_id, fiscal_year) pair.
    """
    return get_metric_value(metric_id, fiscal_year)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Calculate and format the percentage change from *old_value* → *new_value*.

    Args:
        new_value: The more recent period's value.
        old_value: The prior period's value.
        decimals: Number of decimal places to round the result to (default: 1).

    Returns:
        A string like "14.3%" that represents the percentage change,
        rounded to the requested precision and including the percent sign.
    """
    return calculate_percentage_change(new_value, old_value, decimals)


# ––– Supplementary / distractor wrappers –––

@make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """List official metric names within a *category* (e.g., "Working-Capital").

    Args:
        category: Category name (case-insensitive).

    Returns:
        A list of official metric names belonging to the provided category.
    """
    return list_metrics_by_category(category)


@make_tool
def get_commentary_for_year_tool(metric_alias: str, fiscal_year: int) -> str:
    """Retrieve stored analyst commentary for a particular metric/year pair.

    Args:
        metric_alias: Human-readable alias for the metric (e.g., "DSO").
        fiscal_year: Four-digit fiscal year.

    Returns:
        Analyst commentary text.  Note that commentary exists only for some
        combinations; a ``ValueError`` is raised otherwise.
    """
    return get_commentary_for_year(metric_alias, fiscal_year)


###############################################################################
# Helper to assemble the ToolCallingAgent                                     #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to all available tools."""

    tool_objs: List[Tool] = [
        resolve_metric_alias_tool,
        get_metric_value_tool,
        calculate_percentage_change_tool,
        list_metrics_by_category_tool,
        get_commentary_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=tool_objs,
        max_steps=10,
        return_full_result=True,
        verbosity_level=0,  # keep stdout/stderr noise minimal
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the tool-calling agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Base URL for the API if using a proxy endpoint")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace will be stored",
    )

    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist artefacts for the evaluation harness
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
