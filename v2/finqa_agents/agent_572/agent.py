import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (assumed to be available in the eval env) --
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Financial-domain tools imported from our augmented toolset -----------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    lookup_metric_id,
    get_metric_value_by_id,
    get_delta_between_years,
    get_unit_conversion_factor_to_million,
    convert_value,
    get_random_fact_about_operating_expenses,
)

###############################################################################
# 1️⃣  Thin wrappers – add rich doc-strings so *smolagents* can build schemas  #
###############################################################################

@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every metric name contained in the synthetic-finance database.

    Returns:
        List[str]: Alphabetically-sorted metric names such as
        ``["assets_under_management", "investment_advisory_revenue", ...]``.
    """

    return list_all_metrics()


@_make_tool
def lookup_metric_id_tool(metric_name: str) -> int:
    """Resolve the *internal* numeric ID for a given financial metric.

    Args:
        metric_name (str): Human-readable name exactly as returned by
            :pyfunc:`list_all_metrics_tool` (e.g. ``"investment_advisory_revenue"``).

    Returns:
        int: The internal primary-key representing the metric inside the DB.
    """

    return lookup_metric_id(metric_name)


@_make_tool
def get_metric_value_by_id_tool(year: int, metric_id: int) -> Tuple[float, str]:
    """Fetch a metric’s value and its unit for the specified *calendar* year.

    Args:
        year (int): Calendar year (e.g. ``2008``).
        metric_id (int): Numeric ID obtained via
            :pyfunc:`lookup_metric_id_tool`.

    Returns:
        Tuple[float, str]: ``(value, unit_name)`` where *unit_name* is either
        ``"million"`` or ``"billion"``.
    """

    return get_metric_value_by_id(year, metric_id)


@_make_tool
def get_delta_between_years_tool(metric_id: int, from_year: int, to_year: int) -> Tuple[float, str]:
    """Return the absolute change for *metric_id* between two years.

    The arithmetic is ``delta = value_in_to_year − value_in_from_year``.

    Args:
        metric_id (int): Numeric ID of the metric.
        from_year (int): Earlier calendar year.
        to_year (int): Later calendar year.

    Returns:
        Tuple[float, str]: ``(delta_value, unit_name)``.  A *negative* delta
        means the metric decreased in *to_year* relative to *from_year*.
    """

    return get_delta_between_years(metric_id, from_year, to_year)


@_make_tool
def get_unit_conversion_factor_to_million_tool(unit_name: str) -> Optional[float]:
    """Return the multiplier that converts *unit_name* into **millions** of USD.

    Args:
        unit_name (str): Either ``"million"`` or ``"billion"``.  Passing a
            non-monetary unit such as ``"percent"`` will yield ``None``.

    Returns:
        Optional[float]: Multiplier to convert the given unit → millions, or
        ``None`` when such a conversion is undefined.
    """

    return get_unit_conversion_factor_to_million(unit_name)


@_make_tool
def convert_value_tool(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a monetary *value* from *from_unit* to *to_unit*.

    Args:
        value (float): Numeric amount to convert.
        from_unit (str): Source unit (``"million"`` | ``"billion"``).
        to_unit (str): Target unit (``"million"`` | ``"billion"``).

    Returns:
        float: Converted value.
    """

    return convert_value(value, from_unit, to_unit)


###############################################################################
# 2️⃣  Distraction tool – irrelevant to the optimal reasoning path            #
###############################################################################

@_make_tool
def get_random_fact_about_operating_expenses_tool(year: int) -> str:  # noqa: D401
    """Return a narrative blurb about operating expenses for *year*.

    This function is *not needed* to answer the target question but is
    provided deliberately to add noise.

    Args:
        year (int): Calendar year.

    Returns:
        str: Human-readable sentence about operating expenses.
    """

    return get_random_fact_about_operating_expenses(year)


###############################################################################
# 3️⃣  Helper to assemble the ToolCallingAgent                                #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str): Hugging-Face / OpenAI chat-model identifier.
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Custom base URL (set to ``None`` unless using a proxy).

    Returns:
        ToolCallingAgent: Configured agent instance ready for `.run(...)`.
    """

    tool_objs = [
        list_all_metrics_tool,
        lookup_metric_id_tool,
        get_metric_value_by_id_tool,
        get_delta_between_years_tool,
        get_unit_conversion_factor_to_million_tool,
        convert_value_tool,
        get_random_fact_about_operating_expenses_tool,  # distraction
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# 4️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent and persist its answer plus verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL (optional)")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call trace",
    )

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Read the system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2. Build and execute the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # ------------------------------------------------------------------
    # 3. Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_blob = {
        "output": final_answer,
        "messages": agent_result.messages,  # may contain complex objects
    }
    # Ensure JSON serialisability
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, default=str, indent=2))


if __name__ == "__main__":
    main()
