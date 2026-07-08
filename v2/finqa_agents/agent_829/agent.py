import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smol-agents imports – present in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError("The 'smolagents' package is required. Install via pip.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    get_metric_value,
    list_cash_conversion_cycle_components,
)

###############################################################################
# Wrap each helper in a smol-agents Tool object
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name stored in the financial database."""

    return list_available_metrics()


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years that contain data for *metric_name*.

    Args:
        metric_name: The exact name of the metric (e.g. ``"DSO"``).
    Returns:
        A sorted list of years (ints) for which the metric has a value.
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Return the numeric value (in days) of *metric_name* for *year*.

    Args:
        metric_name: The metric to look up (e.g. ``"DPO"``).
        year:        Fiscal year, such as 2017.
    Returns:
        The metric's value expressed in **days**.
    """

    return get_metric_value(metric_name, year)


@_make_tool
def list_ccc_components_tool() -> List[str]:
    """Return the canonical CCC component metric names (``["DSO", "DIO", "DPO"]``)."""

    return list_cash_conversion_cycle_components()


###############################################################################
# Build the agent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our financial-analysis tools."""

    tool_objects: List[Tool] = [
        list_available_metrics_tool,
        list_years_for_metric_tool,
        get_metric_value_tool,
        list_ccc_components_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=20,    # include reasoning trace
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – run the agent and persist outputs
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and store the results."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store full agent output & reasoning trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, object] = {
        "answer": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()
