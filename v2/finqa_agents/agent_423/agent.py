import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided by evaluation env
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metric_aliases,
    get_metric_id_from_alias,
    list_years_for_metric,
    get_metric_amount,
    calculate_percentage_change,
    get_total_revenue,  # decoy tool – exposed on purpose
)

# ---------------------------------------------------------------------------
# Tool-wrapper functions (docstrings MUST include parameter descriptions so
# smolagents can derive a JSON schema!)
# ---------------------------------------------------------------------------

@make_tool
def list_all_metric_aliases_tool() -> List[str]:
    """Return every human-readable alias that can reference a metric.

    Args:
        None
    Returns:
        A list containing all metric aliases, sorted alphabetically.
    """
    return list_all_metric_aliases()


@make_tool
def get_metric_id_from_alias_tool(alias: str) -> Optional[int]:
    """Resolve a metric *alias* string to its internal identifier.

    Args:
        alias: The human-readable label (for example, "intrinsic value of stock options exercised").

    Returns:
        The internal ``metric_id`` as an integer, or ``None`` if the alias is unknown.
    """
    return get_metric_id_from_alias(alias)


@make_tool
def list_years_for_metric_tool(metric_id: int) -> List[int]:
    """List all fiscal years for which the specified metric has data.

    Args:
        metric_id: Internal identifier returned by ``get_metric_id_from_alias``.

    Returns:
        A list of fiscal years (integers) sorted in ascending order.
    """
    return list_years_for_metric(metric_id)


@make_tool
def get_metric_amount_tool(metric_id: int, year: int) -> float:
    """Retrieve the numeric amount for a given metric and year.

    Args:
        metric_id: Internal identifier of the metric.
        year: Fiscal year for which the amount is requested (e.g., 2009).

    Returns:
        The disclosed amount for that metric/year (unit per disclosure; for the intrinsic-value metric this is USD millions).
    """
    return get_metric_amount(metric_id, year)


@make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: The later-period figure.
        old_value: The base-period figure.

    Returns:
        Percentage change rounded to one decimal place.
    """
    return calculate_percentage_change(new_value, old_value)


# --------------------------- optional / distraction -------------------------

@make_tool
def get_total_revenue_tool(year: int) -> float:
    """Return the (fabricated) total revenue for the given fiscal year.

    This helper is intentionally *irrelevant* to the question but is exposed
    to increase the search space.

    Args:
        year: Fiscal year (e.g., 2010).

    Returns:
        Total revenue expressed in USD **billions**.
    """
    return get_total_revenue(year)


# ---------------------------------------------------------------------------
# Helper to instantiate a ToolCallingAgent wired to the functions above
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_all_metric_aliases_tool,
        get_metric_id_from_alias_tool,
        list_years_for_metric_tool,
        get_metric_amount_tool,
        calculate_percentage_change_tool,
        get_total_revenue_tool,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=2,  # concise stdout; full trace saved separately
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the LLM-powered financial analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning & tool-call trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI format).")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider.")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if needed.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
