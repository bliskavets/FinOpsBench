import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_plan_categories,
    get_plan_category_id,
    list_metrics_for_pair,
    get_metric_value,
    get_weighted_average_price,
    is_category_approved,
)

# ---------------------------------------------------------------------------
# smolagents requires **Google-style** docstrings with explicit ``Args`` /
# ``Returns`` sections so that it can derive JSON schemas for the tools.  We
# therefore provide fully-specified docstrings for every wrapper.
# ---------------------------------------------------------------------------


@tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the disclosure database.

    Args:
        None
    Returns:
        List[int]: Ascending list of fiscal-year integers (e.g. ``[2004, 2005, ...]``).
    """
    return list_fiscal_years()


@tool
def list_plan_categories_tool() -> List[str]:
    """Return the names of all equity-plan categories.

    Args:
        None
    Returns:
        List[str]: Plan-category names such as ``"approved"``, ``"total"``.
    """
    return list_plan_categories()


@tool
def get_plan_category_id_tool(name: str) -> Optional[int]:
    """Translate a plan-category *name* into its internal identifier.

    Args:
        name (str): The textual category name (for example, ``"total"``).
    Returns:
        Optional[int]: The numeric ID if the category exists, otherwise ``None``.
    """
    return get_plan_category_id(name)


@tool
def list_metrics_for_pair_tool(year: int, category_name: str) -> List[str]:
    """Enumerate every metric stored for a *(year, category)* pair.

    Args:
        year (int): Fiscal year (e.g. ``2006``).
        category_name (str): Plan-category name (e.g. ``"total"``).
    Returns:
        List[str]: Metric names available for the combination – for example
        ``["to_be_issued", "remaining_available", "weighted_avg_price"]``.
    """
    return list_metrics_for_pair(year, category_name)


@tool
def get_metric_value_tool(year: int, category_name: str, metric_name: str) -> Optional[Union[int, float]]:
    """Return the numeric value of a metric for a *(year, category)* pair.

    Args:
        year (int): Fiscal year (e.g. ``2006``).
        category_name (str): Plan-category name.
        metric_name (str): Metric identifier such as ``"to_be_issued"``.
    Returns:
        Optional[Union[int, float]]: The metric’s value, or ``None`` if absent.
    """
    return get_metric_value(year, category_name, metric_name)


@tool
def get_weighted_average_price_tool(year: int, category_name: str) -> Optional[float]:
    """Return the weighted-average exercise price (noise metric).

    Args:
        year (int): Fiscal year.
        category_name (str): Plan-category name.
    Returns:
        Optional[float]: Weighted-average exercise price, or ``None`` when not recorded.
    """
    return get_weighted_average_price(year, category_name)


@tool
def is_category_approved_tool(category_name: str) -> Optional[bool]:
    """Tell whether a plan category was approved by security holders.

    Args:
        category_name (str): Plan-category name.
    Returns:
        Optional[bool]: ``True`` if approved, ``False`` if not approved, ``None`` if unknown.
    """
    return is_category_approved(category_name)


# All tools exposed to the agent
TOOLS = [
    list_fiscal_years_tool,
    list_plan_categories_tool,
    get_plan_category_id_tool,
    list_metrics_for_pair_tool,
    get_metric_value_tool,
    get_weighted_average_price_tool,  # distraction / optional
    is_category_approved_tool,        # distraction / optional
]


# ---------------------------------------------------------------------------
# Helper for building a ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` that knows about the finance-disclosure tools.

    Args:
        model_name (str): OpenAI (or compatible) chat-model identifier.
        api_key (Optional[str]): API key (if required by the backend).
        api_base (Optional[str]): Alternative base URL for the model endpoint.
    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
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
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – docstring style enforced above
    """Run the LLM agent with the provided system prompt and persist outputs."""
    parser = argparse.ArgumentParser(description="Run the equity-plan QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
