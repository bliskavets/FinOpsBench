import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents is provided in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific implementation helpers (augmented tool-set)
# ---------------------------------------------------------------------------
import tools_augmented as _tz

###############################################################################
# Helper – build *Tool* wrappers with Google-style docstrings
###############################################################################

@_make_tool
def get_starting_asbestos_cases_tool(year: int) -> int:
    """Return asbestos cases pending at the **beginning** of *year*.

    Args:
        year (int): Calendar year (e.g. ``2009``).

    Returns:
        int: Number of pending cases on 1-Jan of *year*.
    """
    return _tz.get_starting_asbestos_cases(year)


@_make_tool
def get_asbestos_adjustments_tool(year: int) -> int:
    """Return book-keeping adjustments to asbestos cases in *year*.

    Args:
        year (int): Calendar year.

    Returns:
        int: Net adjustments (positive / negative).
    """
    return _tz.get_asbestos_adjustments(year)


@_make_tool
def get_asbestos_new_cases_tool(year: int) -> int:
    """Return number of **new** asbestos cases filed in *year*.

    Args:
        year (int): Calendar year.

    Returns:
        int: Count of new filings.
    """
    return _tz.get_asbestos_new_cases(year)


@_make_tool
def get_asbestos_resolved_cases_tool(year: int) -> int:
    """Return asbestos cases **resolved** in *year*.

    Args:
        year (int): Calendar year.

    Returns:
        int: Number of cases resolved (always ≥ 0).
    """
    return _tz.get_asbestos_resolved_cases(year)


@_make_tool
def calculate_pending_asbestos_cases_tool(year: int) -> int:
    """Derive year-end **pending** asbestos cases for *year*.

    Formula:
        pending = starting + adjustments + new − resolved

    Args:
        year (int): Calendar year.

    Returns:
        int: Pending cases as of 31-Dec *year*.
    """
    return _tz.calculate_pending_asbestos_cases(year)


@_make_tool
def compare_pending_cases_tool(year_a: int, year_b: int) -> int:
    """Return numeric change in pending cases: *pending_b − pending_a*.

    Args:
        year_a (int): Base year.
        year_b (int): Comparison year.

    Returns:
        int: Positive for increase, negative for decline.
    """
    return _tz.compare_pending_cases(year_a, year_b)


@_make_tool
def compute_percentage_change_tool(original_value: int, new_value: int, decimals: int = 1) -> str:
    """Convert two values into a formatted percentage change string.

    Args:
        original_value (int): Baseline value.
        new_value (int): New or comparison value.
        decimals (int, optional): Decimal places. Defaults to 1.

    Returns:
        str: Percentage change, e.g. "-5.1%".
    """
    return _tz.compute_percentage_change(original_value, new_value, decimals=decimals)


###############################################################################
# Distraction / flavour wrappers – *not* needed for the optimal plan
###############################################################################

@_make_tool
def get_total_settlement_amount_tool(category: str, start_year: Optional[int] = None, end_year: Optional[int] = None) -> float:
    """Return aggregate lawsuit settlements (USD mn) for *category*.

    Args:
        category (str): Lawsuit category (e.g. "asbestos").
        start_year (int, optional): Inclusive start year filter.
        end_year (int, optional): Inclusive end year filter.

    Returns:
        float: Total settlement amount in million USD.
    """
    return _tz.get_total_settlement_amount(category, start_year=start_year, end_year=end_year)


@_make_tool
def get_economic_indicator_tool(year: int, indicator: str) -> float:
    """Return an economic *indicator*’s value for *year* (noise tool).

    Args:
        year (int): Calendar year.
        indicator (str): Indicator name (e.g. "gdp_growth").

    Returns:
        float: Indicator value.
    """
    return _tz.get_economic_indicator(year, indicator)


###############################################################################
# Collect the Tool objects
###############################################################################

_TOOL_OBJECTS: List[Any] = [
    get_starting_asbestos_cases_tool,
    get_asbestos_adjustments_tool,
    get_asbestos_new_cases_tool,
    get_asbestos_resolved_cases_tool,
    calculate_pending_asbestos_cases_tool,
    compare_pending_cases_tool,
    compute_percentage_change_tool,
    # distraction tools
    get_total_settlement_amount_tool,
    get_economic_indicator_tool,
]


###############################################################################
# Build configured ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smol-agents *ToolCallingAgent* pre-loaded with finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the financial QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM chat model name.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (e.g. OpenAI).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model API (optional).")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
