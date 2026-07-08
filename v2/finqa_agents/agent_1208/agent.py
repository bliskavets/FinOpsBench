import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided by evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_from_alias,
    get_category_name,
    list_available_metrics,
    get_sales_metric,
    get_revenue_components,
    get_revenue_component,
    sum_values,
    calculate_percentage,
)

###############################################################################
# Wrapper functions – each Python helper is exposed as a smolagents Tool
###############################################################################


@_make_tool
def get_category_id_from_alias_tool(alias: str) -> int:
    """Resolve a textual alias for a product category.

    Args:
        alias: Any spelling / capitalisation of a category name such as
            "men", "Men's", "MEN", etc.

    Returns:
        The canonical internal category *id* associated with the alias.
    """
    return get_category_id_from_alias(alias)


@_make_tool
def get_category_name_tool(category_id: int) -> str:
    """Fetch the canonical category name for an internal id.

    Args:
        category_id: The integer identifier obtained from
            ``get_category_id_from_alias_tool``.

    Returns:
        The canonical product-category name (e.g. "Men").
    """
    return get_category_name(category_id)


@_make_tool
def list_available_metrics_tool(category_id: int, year: int) -> List[str]:
    """List metric names stored for (*category_id*, *year*).

    Args:
        category_id: Internal category id.
        year: Fiscal year of interest (e.g., 2006).

    Returns:
        A list of metric names such as ``["net_sales_thousands", "returns_thousands"]``.
    """
    return list_available_metrics(category_id, year)


@_make_tool
def get_sales_metric_tool(category_id: int, year: int, metric: str) -> int:
    """Fetch a numeric sales metric for a category and year.

    Args:
        category_id: Internal category id.
        year: Fiscal year (e.g., 2006).
        metric: Metric identifier, e.g. "net_sales_thousands".

    Returns:
        The *amount* stored for the requested metric (integer).
    """
    return get_sales_metric(category_id, year, metric)


@_make_tool
def get_revenue_components_tool(year: int) -> Dict[str, int]:
    """Retrieve all recorded revenue components for a given year.

    Args:
        year: Fiscal year (e.g., 2006).

    Returns:
        Mapping of component name → amount, for example
            ``{"net_sales_thousands": 414992, "license_revenues_thousands": 15697}``.
    """
    return get_revenue_components(year)


@_make_tool
def get_revenue_component_tool(year: int, component: str) -> int:
    """Fetch a single revenue component.

    Args:
        year: Fiscal year.
        component: Component name as stored in the database, e.g.
            "total_net_revenues_thousands".

    Returns:
        The component amount (integer).
    """
    return get_revenue_component(year, component)


@_make_tool
def sum_values_tool(values: List[Union[int, float]]) -> Union[int, float]:
    """Return the arithmetic sum of a sequence of numeric values.

    Args:
        values: List of numbers to be summed.

    Returns:
        The total (same numeric type family as inputs).
    """
    # Ensure JSON numbers map cleanly to Python float, but preserve ints when possible.
    numeric_values: List[float] = [float(v) for v in values]
    return sum_values(numeric_values)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of digits after the decimal point in the output string.

    Returns:
        Percentage string such as "59.4%".
    """
    return calculate_percentage(part, whole, decimals)


###############################################################################
# Helper – assemble the ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ``ToolCallingAgent`` wired to finance tools.

    Args:
        model_name: HuggingFace / OpenAI chat-model identifier.
        api_key: API key for the model provider (if required).
        api_base: Custom API base URL (optional).

    Returns:
        Configured ``ToolCallingAgent`` ready to be ``run()``.
    """

    tool_objects: List[Tool] = [
        get_category_id_from_alias_tool,
        get_category_name_tool,
        list_available_metrics_tool,
        get_sales_metric_tool,
        get_revenue_components_tool,
        get_revenue_component_tool,
        sum_values_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI script
    """Execute the LLM agent and persist its outputs (concise & verbose)."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File in which the agent's final answer will be stored")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Name of the chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (if required by the provider)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist concise answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose trace for debugging
    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
