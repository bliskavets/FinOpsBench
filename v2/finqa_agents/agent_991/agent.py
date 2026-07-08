import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must be present in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the tests install smolagents
    raise ImportError(
        "The `smolagents` package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_performance_target_value,
    aggregate_operating_cash_flow,
    convert_unit,
    compute_percentage,
    list_business_segments,
    get_segment_cash_flow,
    get_eps_target,  # distractor
)

# ---------------------------------------------------------------------------
# Wrap each function with smolagents' @tool decorator.  IMPORTANT: every
# argument MUST be documented in the docstring or the JSON-schema generation
# inside smolagents will raise an exception.  We therefore provide explicit
# "Args:" sections for all tools that accept parameters.
# ---------------------------------------------------------------------------


@make_tool
def get_performance_target_value_tool(year: int, metric_name: str) -> Tuple[float, str]:
    """Return Entergy's *target* value for a given KPI and fiscal year.

    Args:
        year: Fiscal year (e.g., 2011).
        metric_name: Descriptive name of the metric (e.g., "Operating Cash Flow").

    Returns:
        A tuple ``(value, unit)`` where ``value`` is the numeric target and
        ``unit`` is the unit of measurement ("billion", "million", etc.).
    """

    return get_performance_target_value(year, metric_name)


@make_tool
def aggregate_operating_cash_flow_tool(year: int, output_unit: str = "billion") -> float:
    """Aggregate operating cash flow across *all* business segments.

    Args:
        year: Fiscal year to query.
        output_unit: Desired output unit – accepted values are "million" or
            "billion".  Defaults to "billion".

    Returns:
        The total operating cash flow for the specified year expressed in the
        chosen ``output_unit``.
    """

    return aggregate_operating_cash_flow(year, output_unit)


@make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *amount* from one unit to another.

    Args:
        amount: Numeric monetary value to convert.
        from_unit: Unit in which the ``amount`` is currently expressed – e.g.,
            "million" or "billion".
        to_unit: Unit into which to convert the ``amount``.

    Returns:
        The converted monetary value in the requested ``to_unit``.
    """

    return convert_unit(amount, from_unit, to_unit)


@make_tool
def compute_percentage_tool(part: float, whole: float) -> float:
    """Compute a simple percentage: (``part`` / ``whole``) × 100.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction.

    Returns:
        The resulting percentage as a floating-point number.
    """

    return compute_percentage(part, whole)


@make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments tracked in the database."""

    return list_business_segments()


@make_tool
def get_segment_cash_flow_tool(year: int, segment_name: str, output_unit: str) -> float:
    """Retrieve a *single* business segment's operating cash flow.

    Args:
        year: Fiscal year to query.
        segment_name: Name of the segment (case-insensitive).
        output_unit: Desired unit – "million" or "billion".

    Returns:
        Operating cash-flow figure for that segment expressed in ``output_unit``.
    """

    return get_segment_cash_flow(year, segment_name, output_unit)


# Optional distractor tool – left available intentionally --------------------
@make_tool
def get_eps_target_tool(year: int) -> float:
    """Return the *earnings-per-share* target value for the given fiscal year.

    Args:
        year: Fiscal year (e.g., 2011).

    Returns:
        The EPS target (USD per share).  This tool is not required for the
        optimal solution but is exposed as a plausible distraction.
    """

    return get_eps_target(year)


# ---------------------------------------------------------------------------
# Factory that builds the ToolCallingAgent wired to all tools.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent ready for use."""

    tool_objects = [
        get_performance_target_value_tool,
        aggregate_operating_cash_flow_tool,
        convert_unit_tool,
        compute_percentage_tool,
        list_business_segments_tool,
        get_segment_cash_flow_tool,
        get_eps_target_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # produce detailed reasoning trace
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script entry
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
