import argparse
import json
from pathlib import Path
from typing import Optional, List

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# smol-agents core imports
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in eval env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions provided by our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_metric_id,
    get_company_metric_value,
    list_business_segments,
    get_segment_metric_value,
    compute_percentage_change,
)

###############################################################################
#  Helper – wrap plain callables in smol-agents *Tool* objects with **proper**
#  doc-strings so that JSON-schema generation works.  Every parameter must be
#  documented under an "Args:" section (Google style) – otherwise smolagents
#  raises a DocstringParsingException, which happened in the previous run.
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return an alphabetically sorted list of all metric names present in
    the synthetic data-warehouse.

    Returns:
        List[str]: Alphabetically sorted metric names, e.g. ``["adjusted ebitda", "segment income", ...]``.
    """
    return list_available_metrics()


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable *metric_name* to the internal ``metric_id``.

    Args:
        metric_name (str): The metric name as it appears in the warehouse, e.g. "segment income".

    Returns:
        int: Surrogate ``metric_id`` for later look-ups.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_company_metric_value_tool(metric_id: int, fiscal_year: int) -> float:
    """Return the company-wide amount (in millions of USD) for a given metric/year.

    Args:
        metric_id (int): Internal id obtained via :pyfunc:`get_metric_id_tool`.
        fiscal_year (int): Four-digit fiscal year, e.g. ``2019``.

    Returns:
        float: Amount expressed in millions of USD.
    """
    return get_company_metric_value(metric_id, fiscal_year)


@_make_tool
def list_business_segments_tool() -> List[str]:
    """List all business segment names stored in the warehouse.

    Returns:
        List[str]: Business segment names (this is a *distractor* tool).
    """
    return list_business_segments()


@_make_tool
def get_segment_metric_value_tool(metric_id: int, fiscal_year: int, segment_name: str) -> float:
    """Return the value (in millions) for *metric_id* / *fiscal_year* restricted
    to a particular business segment.

    Args:
        metric_id (int): Internal metric identifier.
        fiscal_year (int): Fiscal year, e.g. ``2019``.
        segment_name (str): Business segment name, e.g. "consumer packaging".

    Returns:
        float: Metric amount for the specified segment (millions USD).
    """
    return get_segment_metric_value(metric_id, fiscal_year, segment_name)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 2) -> str:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        new_value (float): The more recent value.
        old_value (float): The prior-period value.
        precision (int, optional): Decimal places to keep. Defaults to ``2``.

    Returns:
        str: Formatted percentage like ``"4.84%"``.
    """
    return compute_percentage_change(new_value, old_value, precision)


# ---------------------------------------------------------------------------
# Agent construction helper
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our financial tools.

    Args:
        model_name (str): Chat-model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): LLM provider API key.
        api_base (Optional[str]): Optional custom API base.

    Returns:
        ToolCallingAgent: Configured agent instance ready for ``run()``.
    """

    tools = [
        list_available_metrics_tool,
        get_metric_id_tool,
        get_company_metric_value_tool,
        list_business_segments_tool,      # distractor
        get_segment_metric_value_tool,    # distractor
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,           # generous budget – optimal path uses ~4
        verbosity_level=20,     # capture reasoning for verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple CLI
    """Run the LLM-powered agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool-calling abilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (if any)")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call transcripts",
    )
    args = parser.parse_args()

    # 1️⃣ read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣ build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣ persist outputs
    Path(args.output).write_text(final_answer)

    # Save verbose reasoning / tool calls for debugging
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
