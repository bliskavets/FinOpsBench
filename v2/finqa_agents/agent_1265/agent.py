import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_years_for_metric,
    get_state_local_percentage_by_year,
    get_active_healthcare_trend_change,
    compute_rate_delta,
    list_tax_metric_codes,
    get_metric_description,
    get_inactive_healthcare_changes,
    get_random_factoid,
)

###############################################################################
# Tool wrappers – each helper is exposed to smolagents via the @tool decorator
###############################################################################


@_make_tool
def get_years_for_metric_tool(metric_code: str) -> List[int]:
    """Return all fiscal years for which a tax metric is stored.

    Args:
        metric_code (str): The *code* of the tax metric (e.g. ``"state_local_after_federal"``).

    Returns:
        List[int]: Sorted list of calendar years for which the metric is present.
    """

    return get_years_for_metric(metric_code)


@_make_tool
def get_state_local_percentage_by_year_tool(year: int) -> float:
    """Return the percentage value of the *state & local income taxes after federal income tax effects* metric for a given year.

    Args:
        year (int): Fiscal year for which the percentage should be returned (e.g. ``2002``).

    Returns:
        float: Percentage value for the requested year.
    """

    return get_state_local_percentage_by_year(year)


@_make_tool
def get_active_healthcare_trend_change_tool() -> Dict[str, float]:
    """Fetch the *active* health-care cost-trend change record.

    Returns:
        Dict[str, float]: Dictionary with keys ``old_rate``, ``new_rate`` and ``effective_year``.
    """

    return get_active_healthcare_trend_change()


@_make_tool
def compute_rate_delta_tool(old_rate: float, new_rate: float) -> float:
    """Compute the difference ``new_rate – old_rate``.

    Args:
        old_rate (float): Original percentage rate.
        new_rate (float): New percentage rate after the change.

    Returns:
        float: Arithmetic delta between the two rates.
    """

    return compute_rate_delta(old_rate, new_rate)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for the optimal plan)
# ---------------------------------------------------------------------------


@_make_tool
def list_tax_metric_codes_tool() -> List[str]:
    """List **all** tax-metric codes available in the database.

    Returns:
        List[str]: Alphabetically sorted list of metric codes.
    """

    return list_tax_metric_codes()


@_make_tool
def get_metric_description_tool(code: str) -> str:
    """Return a human-readable description for a given tax-metric code.

    Args:
        code (str): Metric code whose description is requested.

    Returns:
        str: Descriptive text for the metric.
    """

    return get_metric_description(code)


@_make_tool
def get_inactive_healthcare_changes_tool() -> List[Dict[str, Any]]:
    """Return historical, *inactive* health-care trend changes.

    Returns:
        List[Dict[str, Any]]: Each dict has keys ``old_rate``, ``new_rate`` and ``effective_year``.
    """

    tuples = get_inactive_healthcare_changes()
    return [
        {"old_rate": t[0], "new_rate": t[1], "effective_year": t[2]} for t in tuples
    ]


@_make_tool
def get_random_factoid_tool() -> str:
    """Return a random, irrelevant finance factoid stored in the database.

    Returns:
        str: A random factoid.
    """

    return get_random_factoid()


###############################################################################
# Helper for assembling the ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to all defined tools.

    Args:
        model_name (str): Identifier of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Optional custom base URL for the API endpoint.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    all_tools: List[Tool] = [
        get_years_for_metric_tool,
        get_state_local_percentage_by_year_tool,
        get_active_healthcare_trend_change_tool,
        compute_rate_delta_tool,
        # – decoys below –
        list_tax_metric_codes_tool,
        get_metric_description_tool,
        get_inactive_healthcare_changes_tool,
        get_random_factoid_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system_prompt.txt")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="Model provider API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": str(agent_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    # Allow graceful Ctrl-C during manual testing
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)