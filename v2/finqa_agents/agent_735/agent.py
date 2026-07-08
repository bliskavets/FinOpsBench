import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency : smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation infra should provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool implementations (augmented FINANCE toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    list_metrics_available_for_year,
    fetch_metric_amount,
    get_all_metric_values,
    list_vendor_names,
    get_total_vendor_receivables,
    list_derivative_contracts,
)

###############################################################################
# Tool wrappers – each Python function is exposed to the LLM via @tool       #
###############################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[str]:
    """Return every fiscal year recorded in the allowance database."""

    return list_available_fiscal_years()


@_make_tool
def list_metrics_available_for_year_tool(year: str) -> List[str]:
    """List allowance metrics for a specific fiscal year.

    Args:
        year (str): Four-digit fiscal year (e.g., "2006").

    Returns:
        List[str]: Metric names available for *year*.
    """

    return list_metrics_available_for_year(year)


@_make_tool
def fetch_metric_amount_tool(year: str, metric_name: str) -> int:
    """Fetch the numeric amount (in millions) for a given metric/year pair.

    Args:
        year (str): Fiscal year, e.g. "2004".
        metric_name (str): Metric to retrieve, e.g. "beginning_balance".

    Returns:
        int: Amount expressed in millions.

    Raises:
        ValueError: If the metric is absent for the given year.
    """

    amount = fetch_metric_amount(year, metric_name)
    if amount is None:
        raise ValueError(f"Metric '{metric_name}' not found for fiscal year {year}.")
    return amount


@_make_tool
def get_all_metric_values_tool(metric_name: str) -> Dict[str, int]:
    """Return the values of *metric_name* for all fiscal years.

    Args:
        metric_name (str): One allowance metric (e.g., "beginning_balance").

    Returns:
        Dict[str, int]: Mapping {year -> amount}.
    """

    return get_all_metric_values(metric_name)


# --------------------------  Distraction tools  ----------------------------

@_make_tool
def list_vendor_names_tool(year: str) -> List[str]:
    """Return vendor names that have non-trade receivables in the given year.

    Args:
        year (str): Four-digit fiscal year.

    Returns:
        List[str]: Alphabetically sorted vendor names.
    """

    return list_vendor_names(year)


@_make_tool
def get_total_vendor_receivables_tool(year: str) -> float:
    """Return aggregate vendor non-trade receivables for *year*.

    Args:
        year (str): Four-digit fiscal year, e.g., "2006".

    Returns:
        float: Total vendor non-trade receivables (millions of USD).
    """

    return get_total_vendor_receivables(year)


@_make_tool
def list_derivative_contracts_tool(year: str) -> List[Dict[str, Any]]:
    """List derivative contracts for a fiscal year (decoy tool).

    Args:
        year (str): Fiscal year.

    Returns:
        List[Dict[str, Any]]: Details of derivative contracts.
    """

    return list_derivative_contracts(year)


# ---------------------------------------------------------------------------
# Helper to build the LLM-powered agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        list_available_fiscal_years_tool,
        list_metrics_available_for_year_tool,
        fetch_metric_amount_tool,
        get_all_metric_values_tool,
        list_vendor_names_tool,
        get_total_vendor_receivables_tool,
        list_derivative_contracts_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,  # concise logging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – executes the agent and stores outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # `run_result` may be a dict (newer smolagents) or an object with `.output`
    if isinstance(run_result, dict):
        final_answer = str(run_result.get("output", "")).strip()
        verbose_payload = run_result  # already JSON-serialisable
    else:
        final_answer = str(getattr(run_result, "output", "")).strip()
        # Safely serialise by falling back to str for non-serialisable objects
        verbose_payload = json.loads(json.dumps(run_result, default=str))

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
