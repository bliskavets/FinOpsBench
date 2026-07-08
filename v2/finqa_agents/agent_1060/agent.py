import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in execution env
    raise ImportError(
        "The `smolagents` package is required. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (our augmented toolset)
# ---------------------------------------------------------------------------
import tools_augmented as _impl  # noqa:  E402

###############################################################################
# Tool wrappers – exposed to the LLM agent                                    #
###############################################################################
# smol-agents requires well-structured Google-style docstrings so that it can
# derive JSON schemas for the arguments. Each docstring therefore contains:
#  • A short human-readable name (first line)
#  • A blank line
#  • Args:  section with each argument documented on its own line
#  • Returns: section
###############################################################################


@_make_tool
def get_metric_value_tool(year: int, metric_code: str) -> float:
    """Get stored financial metric.

    Args:
        year: Fiscal year of interest (e.g., 2007).
        metric_code: Code such as "free_cash_flow" or "cash_from_ops".

    Returns:
        The requested metric value (millions, float).
    """
    return _impl.get_metric_value(year, metric_code)


@_make_tool
def list_capex_segments_tool(year: int) -> List[str]:
    """List capital-expenditure segments.

    Args:
        year: Fiscal year (e.g., 2007).

    Returns:
        A list of segment names that have cap-ex entries for the year.
    """
    return _impl.list_capex_segments(year)


@_make_tool
def get_capex_for_segment_tool(year: int, segment: str) -> float:
    """Capital spending for one segment.

    Args:
        year: Fiscal year (e.g., 2007).
        segment: Segment name obtained from list_capex_segments.

    Returns:
        Capital-spending cash outflow as a negative float (millions).
    """
    return _impl.get_capex_for_segment(year, segment)


@_make_tool
def round_to_nearest_million_tool(value: Union[int, float]) -> int:
    """Round to nearest whole million.

    Args:
        value: Numeric value to round.

    Returns:
        Rounded integer value (millions).
    """
    return _impl.round_to_nearest_million(value)


@_make_tool
def absolute_value_tool(value: Union[int, float]) -> float:
    """Absolute value helper.

    Args:
        value: Number that may be positive or negative.

    Returns:
        The absolute (non-negative) value as float.
    """
    return _impl.absolute_value(value)


@_make_tool
def add_numbers_tool(a: Union[int, float], b: Union[int, float]) -> float:
    """Add two numbers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        Sum of the two numbers as float.
    """
    return _impl.add_numbers(a, b)


@_make_tool
def sum_numbers_tool(numbers: List[Union[int, float]]) -> float:
    """Sum a list of numbers.

    Args:
        numbers: List of numeric values.

    Returns:
        The arithmetic sum as float.
    """
    return _impl.sum_numbers(numbers)

###############################################################################
# Decoy / supplementary tools (not needed for the optimal answer path)        #
###############################################################################


@_make_tool
def get_exchange_rate_tool(year: int, pair: str) -> float:
    """Historical FX rate (decoy).

    Args:
        year: Fiscal year of interest.
        pair: Currency pair such as "EUR/USD".

    Returns:
        Mid-market exchange rate as float.
    """
    return _impl.get_exchange_rate(year, pair)


@_make_tool
def get_total_loan_commitments_tool(year: int) -> float:
    """Total loan commitments (decoy).

    Args:
        year: Fiscal year.

    Returns:
        Total committed amount (millions, float).
    """
    return _impl.get_total_loan_commitments(year)

###############################################################################
# Helper – build the agent                                                    #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our toolset.

    Args:
        model_name: Hugging Face / OpenAI chat-model identifier.
        api_key: API key for the LLM provider.
        api_base: Optional custom API base URL.

    Returns:
        Configured ToolCallingAgent instance.
    """

    tool_list = [
        # Core tools required for the shortest correct chain
        get_metric_value_tool,
        list_capex_segments_tool,
        get_capex_for_segment_tool,
        round_to_nearest_million_tool,
        absolute_value_tool,
        add_numbers_tool,
        sum_numbers_tool,
        # Decoys
        get_exchange_rate_tool,
        get_total_loan_commitments_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
# Main CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the agent with the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider.")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # smol-agents returns an AgentResult object with `.output`
    final_answer = getattr(agent_result, "output", str(agent_result)).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "agent_result": repr(agent_result),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
