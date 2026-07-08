import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    # smolagents core ---------------------------------------------------------
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required to run the agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (backed by the augmented DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories as _list_categories,
    list_metrics_in_category as _list_metrics_in_category,
    describe_metric as _describe_metric,
    get_metric_value as _get_metric_value,
    get_weighted_avg_risk_free_rate as _get_weighted_avg_risk_free_rate,
    get_dividend_yield as _get_dividend_yield,
    compare_two_metrics as _compare_two_metrics,
)

###############################################################################
# Tool wrappers ‑- exposed to the LLM -----------------------------------------
###############################################################################


@tool
def list_categories() -> List[str]:
    """Return every category name stored in the analytical database."""

    return _list_categories()


@tool
def list_metrics_in_category(category_name: str) -> List[str]:
    """List all metric codes that belong to a given category.

    Args:
        category_name (str): Exact name of the category whose metric codes you
            want to list.

    Returns:
        List[str]: Ordered list of metric codes that reside in the category.
    """

    return _list_metrics_in_category(category_name)


@tool
def describe_metric(metric_code: str) -> Optional[str]:
    """Retrieve a human-readable label for a metric code.

    Args:
        metric_code (str): Canonical metric identifier, e.g. ``"dividend_yield"``.

    Returns:
        Optional[str]: Metric label if it exists, otherwise ``None``.
    """

    return _describe_metric(metric_code)


@tool
def get_metric_value(metric_code: str, fiscal_year: int) -> Optional[float]:
    """Generic accessor returning the numeric percentage for *metric*/*year*.

    Args:
        metric_code (str): Canonical metric identifier (e.g. ``"weighted_avg_risk_free_rate"``).
        fiscal_year (int): Fiscal year the value relates to (e.g. ``2013``).

    Returns:
        Optional[float]: Numeric percentage value, or ``None`` if missing.
    """

    return _get_metric_value(metric_code, fiscal_year)


@tool
def get_weighted_avg_risk_free_rate(year: int) -> Optional[float]:
    """Convenience wrapper that returns the weighted-average risk-free rate.

    Args:
        year (int): Fiscal year, for example ``2013``.

    Returns:
        Optional[float]: Risk-free rate in percentage points.
    """

    return _get_weighted_avg_risk_free_rate(year)


@tool
def get_dividend_yield(year: int) -> Optional[float]:
    """Return the dividend yield for a specified fiscal year.

    Args:
        year (int): Fiscal year, for example ``2013``.

    Returns:
        Optional[float]: Dividend yield percentage, or ``None`` if unavailable.
    """

    return _get_dividend_yield(year)


@tool
def compare_two_metrics(metric_code_a: str, metric_code_b: str, year: int) -> Optional[str]:
    """Compare two metrics for the same fiscal year.

    Args:
        metric_code_a (str): Canonical code of the *first* metric.
        metric_code_b (str): Canonical code of the *second* metric.
        year (int): Fiscal year to perform the comparison for.

    Returns:
        Optional[str]:
            "A>B" if the first metric exceeds the second;
            "A<B" if it is lower;
            "A=B" if they are equal; ``None`` if any data are missing.
    """

    return _compare_two_metrics(metric_code_a, metric_code_b, year)

###############################################################################
# Helper to build the agent ----------------------------------------------------
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all financial tools."""

    tool_registry = [
        list_categories,
        list_metrics_in_category,
        describe_metric,
        get_metric_value,
        get_weighted_avg_risk_free_rate,
        get_dividend_yield,
        compare_two_metrics,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,           # bounded to avoid infinite loops
        return_full_result=True,
    )

###############################################################################
# CLI entry-point -------------------------------------------------------------
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env-var fallback works too)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_json() if hasattr(m, "to_json") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()