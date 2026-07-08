import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_product_revenue,
    fetch_service_revenue,
    fetch_total_discounts,
    fetch_income_statement_metric,
    compute_net_revenue,
    add,
    subtract,
    calculate_ratio,
    to_percentage,
)

###############################################################################
# 🛠  Wrap every helper function in @tool so that the LLM can call it
###############################################################################


@_make_tool
def fetch_product_revenue_tool(year: int) -> float:
    """Return the company's *product* revenue for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve the product revenue (e.g., 2006).

    Returns:
        The amount of product revenue (in US dollars) recognised in the given year.
    """
    return fetch_product_revenue(year)


@_make_tool
def fetch_service_revenue_tool(year: int) -> float:
    """Return the company's *service* revenue for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve the service revenue (e.g., 2006).

    Returns:
        The amount of service revenue (in US dollars) recognised in the given year.
    """
    return fetch_service_revenue(year)


@_make_tool
def fetch_total_discounts_tool(year: int) -> float:
    """Return total revenue *discounts* for a fiscal year.

    Args:
        year: Fiscal year for which to retrieve discount amounts (e.g., 2006).

    Returns:
        The total discounts (in US dollars) recorded against revenue for the year.
    """
    return fetch_total_discounts(year)


@_make_tool
def fetch_income_statement_metric_tool(year: int, metric_name: str) -> float:
    """Return a specified income-statement metric for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., 2006).
        metric_name: Name of the metric to retrieve (e.g., "net_income").

    Returns:
        The requested metric value as a float.
    """
    return fetch_income_statement_metric(year, metric_name)


@_make_tool
def compute_net_revenue_tool(product_rev: float, service_rev: float, discounts: float) -> float:
    """Combine revenue components into **Net Revenue**.

    Net Revenue = product_rev + service_rev − discounts

    Args:
        product_rev: Product revenue in US dollars.
        service_rev: Service revenue in US dollars.
        discounts:   Discounts deducted from revenue in US dollars (positive number).

    Returns:
        Net revenue (in US dollars) for the period.
    """
    return compute_net_revenue(product_rev, service_rev, discounts)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the arithmetic sum *a + b*.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        Sum of the operands.
    """
    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Return the arithmetic difference *a − b*.

    Args:
        a: Minuend.
        b: Subtrahend.

    Returns:
        Result of *a − b*.
    """
    return subtract(a, b)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator*.

    Args:
        numerator: The dividend.
        denominator: The divisor (must be non-zero).

    Returns:
        The calculated ratio.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def to_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a decimal ratio as a percentage string.

    Args:
        value: Ratio expressed as a decimal (e.g., 0.055).
        decimals: Number of decimal places to include in the output string.

    Returns:
        Percentage string (e.g., "5.5%") rounded to the specified precision.
    """
    return to_percentage(value, decimals)


TOOLS: List[Any] = [
    fetch_product_revenue_tool,
    fetch_service_revenue_tool,
    fetch_total_discounts_tool,
    fetch_income_statement_metric_tool,
    compute_net_revenue_tool,
    add_tool,
    subtract_tool,
    calculate_ratio_tool,
    to_percentage_tool,
]


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent helper
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent wired to the tools defined above.

    Args:
        model_name: Identifier of the chat model to use (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the provider (OpenAI-compatible).
        api_base:   Optional custom API base URL.

    Returns:
        A configured ToolCallingAgent instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script entry point
    """Run the agent with the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent’s reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Serialise verbose information – convert non-serialisable objects to str
    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in run_result.messages],
    }

    # 4️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
