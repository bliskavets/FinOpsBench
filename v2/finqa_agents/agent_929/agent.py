import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# -----------------------------------------------------------------------------
# External dependencies – provided by the evaluation environment
# -----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package must be installed in the runtime environment."
    ) from exc

# -----------------------------------------------------------------------------
# Domain-specific tool functions imported from our augmented helper layer
# -----------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_metric_id,
    fetch_amount,
    get_amount_by_names,
    compute_percentage,
    list_all_segments,
    list_metrics_by_category,
    get_currency_info,
)

# -----------------------------------------------------------------------------
# Tool wrappers – each includes an explicit Args/Returns section because
# smolagents converts the docstring to a JSON schema.  Omitting the parameter
# description triggers a DocstringParsingException (the error we are fixing).
# -----------------------------------------------------------------------------


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Retrieve the internal identifier for a business segment.

    Args:
        segment_name: Human-readable segment name (case-insensitive match).

    Returns:
        The **segment_id** integer corresponding to *segment_name*.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Retrieve the internal identifier for a financial metric.

    Args:
        metric_name: Full metric name, e.g. "total net revenues" (case-insensitive).

    Returns:
        The **metric_id** integer corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_amount_tool(metric_id: int, segment_id: int, year: int) -> float:  # noqa: D401
    """Return the numeric amount (in millions USD) for a specific data point.

    Args:
        metric_id: Identifier obtained from *get_metric_id_tool*.
        segment_id: Identifier obtained from *get_segment_id_tool*.
        year: Fiscal year (e.g. 2014).

    Returns:
        The *amount_millions* value for the given metric / segment / year.
    """

    return fetch_amount(metric_id, segment_id, year)


@_make_tool
def get_amount_by_names_tool(metric_name: str, segment_name: str, year: int) -> float:  # noqa: D401
    """Convenience wrapper: resolve names to IDs then fetch the amount.

    Args:
        metric_name: Finance metric label.
        segment_name: Business segment label.
        year: Fiscal year.

    Returns:
        Amount in millions USD matching the query.
    """

    return get_amount_by_names(metric_name, segment_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Compute the percentage share that *part* represents of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        Percentage (rounded to two decimal places).
    """

    return compute_percentage(part, whole)

# -----------------------------------------------------------------------------
# Supplementary / distractor tools – not needed for the optimal solution
# -----------------------------------------------------------------------------


@_make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """List all available business segment names.

    Returns:
        A list of segment names sorted alphabetically.
    """

    return list_all_segments()


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List metric names belonging to a given category (e.g. "Revenue").

    Args:
        category: Metric category filter.

    Returns:
        List of metric names.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_currency_info_tool(code: str) -> Dict[str, str]:  # noqa: D401
    """Fetch meta-data for an ISO currency code (distractor).

    Args:
        code: ISO 4217 currency code, e.g. "USD".

    Returns:
        Dictionary with keys ``code``, ``full_name`` and ``symbol``.
    """

    return get_currency_info(code)

# -----------------------------------------------------------------------------
# Helper – assemble the agent with all tool wrappers wired in
# -----------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent instance."""

    tool_objects = [
        get_segment_id_tool,
        get_metric_id_tool,
        fetch_amount_tool,
        get_amount_by_names_tool,
        compute_percentage_tool,
        list_all_segments_tool,           # noise
        list_metrics_by_category_tool,    # noise
        get_currency_info_tool,           # noise
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# -----------------------------------------------------------------------------
# CLI entry-point – run the agent and persist outputs
# -----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Execute the LLM agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file (txt)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer = result.output.strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
