import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents (the evaluation infra provides it).
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by eval infra
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_gross_long_term_debt,
    list_debt_adjustments,
    get_debt_adjustment,
    get_derived_metric,
    compute_net_long_term_debt,
    calculate_percent_change,
    get_distraction_financial,
)

################################################################################
# smolagents requires every parameter in the Python signature to appear in the #
# docstring.  We therefore wrap each imported function with a thin adapter     #
# decorated via `@tool` so the agent can call it.                              #
################################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a list of fiscal years that have debt data available.

    Returns:
        A list of four-digit fiscal years present in the database.
    """
    return list_available_years()


@_make_tool
def get_gross_long_term_debt_tool(year: int) -> float:
    """Gross long-term debt (before adjustments) for *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2013).

    Returns:
        Gross long-term debt in millions of USD.
    """
    return get_gross_long_term_debt(year)


@_make_tool
def list_debt_adjustments_tool(year: int) -> Dict[str, float]:
    """Return all debt adjustments for *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Mapping {adjustment_type: amount} in millions of USD.
    """
    return list_debt_adjustments(year)


@_make_tool
def get_debt_adjustment_tool(year: int, adjustment_type: str) -> float:
    """Return a specific debt adjustment value.

    Args:
        year: Four-digit fiscal year.
        adjustment_type: E.g., "unamortized_discount".

    Returns:
        Adjustment amount in millions of USD.
    """
    return get_debt_adjustment(year, adjustment_type)


@_make_tool
def get_derived_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a pre-calculated derived metric.

    Args:
        year: Four-digit fiscal year.
        metric_name: Metric name (e.g., "lt_debt_net_of_discounts").

    Returns:
        Metric value in millions of USD.
    """
    return get_derived_metric(year, metric_name)


@_make_tool
def compute_net_long_term_debt_tool(year: int) -> float:
    """Compute long-term debt net of unamortized discounts for *year*.

    Internally performs: gross + adjustment("unamortized_discount").

    Args:
        year: Four-digit fiscal year.

    Returns:
        Net long-term debt in millions of USD.
    """
    return compute_net_long_term_debt(year)


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage change from *old_value* → *new_value*.

    Args:
        old_value: Starting value.
        new_value: Ending value.

    Returns:
        Percentage change computed as (new − old) / old × 100.
    """
    return calculate_percent_change(old_value, new_value)


# A distraction tool kept to mirror the environment; agent should ignore it.
@_make_tool
def get_distraction_financial_tool(year: int, line_item: str) -> float:
    """Return an arbitrary, irrelevant financial line-item value.

    Args:
        year: Four-digit fiscal year.
        line_item: Name of the distraction line-item.

    Returns:
        Amount in millions of USD.
    """
    return get_distraction_financial(year, line_item)


# ---------------------------------------------------------------------------
# Helper: build a ToolCallingAgent wired to the wrapped tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Factory that returns a ready-to-use *ToolCallingAgent*."""

    tool_objects = [
        list_available_years_tool,
        get_gross_long_term_debt_tool,
        list_debt_adjustments_tool,
        get_debt_adjustment_tool,
        get_derived_metric_tool,
        compute_net_long_term_debt_tool,
        calculate_percent_change_tool,
        get_distraction_financial_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # ample yet bounded
        verbosity_level=20,  # include reasoning in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility: make messages JSON-serialisable without relying on ChatMessage type
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert message objects to primitive dicts for JSON dumping."""

    serialised: List[Dict[str, str]] = []
    for m in messages:
        role = getattr(m, "role", "unknown")
        content = getattr(m, "content", repr(m))
        serialised.append({"role": str(role), "content": str(content)})
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the debt-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build the agent and run it
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose reasoning & tool-call history for debugging
    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
