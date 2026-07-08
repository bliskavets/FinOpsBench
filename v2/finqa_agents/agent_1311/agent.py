import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smol-agents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents is provided in the eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    get_year_over_year_changes,
    get_percent_change,
    list_expense_categories,   #  ┐  decoys – not needed for the solution
    get_expense_breakdown,     #  ┘
)

###############################################################################
# 1.  Wrap helper functions with @tool so the LLM can invoke them
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every financial metric tracked in the synthetic database."""

    return list_available_metrics()


@_make_tool
def get_year_over_year_changes_tool(metric_name: str) -> List[Dict]:
    """Return **all** year-over-year change records for *metric_name*.

    Args:
        metric_name: The name of the financial metric (e.g. "depreciation").

    Returns:
        A list of dictionaries.  Each dict has the keys:
            • ``year`` – the current fiscal year.
            • ``compare_to_year`` – the base / prior year.
            • ``percent_change`` – signed integer percentage (+7 means +7 %).
    """

    return get_year_over_year_changes(metric_name)


@_make_tool
def get_percent_change_tool(metric_name: str, year: int, compare_to_year: int) -> int:
    """Return the YoY percent change for *metric_name* in *year* vs *compare_to_year*.

    Args:
        metric_name: Financial metric name (e.g. "depreciation").
        year:        The current fiscal year (e.g. 2014).
        compare_to_year: The base year used for comparison (e.g. 2013).

    Returns:
        Signed integer percentage representing the change (e.g. 7 → +7 %, ‑2 → –2 %).
    """

    return get_percent_change(metric_name, year, compare_to_year)


# ---------------------------------------------------------------------------
# Decoy tools – provided to make the environment more challenging
# ---------------------------------------------------------------------------

@_make_tool
def list_expense_categories_tool() -> List[str]:
    """List expense categories stored in the database (distraction)."""

    return list_expense_categories()


@_make_tool
def get_expense_breakdown_tool(year: int) -> Dict[str, float]:
    """Return a mapping of expense *category → amount (USD millions)* for *year*.

    Args:
        year: Fiscal year for which the breakdown is requested.

    Returns:
        Dictionary whose keys are category names and values are amounts in million USD.
    """

    return get_expense_breakdown(year)

###############################################################################
# 2.  Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a smol-agents ToolCallingAgent."""

    tools = [
        list_available_metrics_tool,
        get_year_over_year_changes_tool,
        get_percent_change_tool,
        list_expense_categories_tool,   # decoy
        get_expense_breakdown_tool,     # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous for a 2-hop reasoning chain
        verbosity_level=20,    # capture reasoning + tool calls for debugging
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point – run the agent and store its outputs
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent using the supplied system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Execute the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write the verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs so the evaluation harness can inspect them
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
