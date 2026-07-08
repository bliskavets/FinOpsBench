import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# smolagents – lightweight library for OpenAI-style function-calling agents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation environment must provide smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_base_capex,
    get_capex_adjustments,
    sum_numbers,
    average,
    compute_net_capex,
    list_quarterly_capex,
)

###############################################################################
# smolagents – tool wrappers                                                  #
###############################################################################

@_tool
def list_segments_tool() -> List[str]:
    """Return the names of all business segments present in the database."""
    return list_segments()


@_tool
def get_base_capex_tool(segment: str, year: int) -> float:
    """Return the *base* capital-expenditure amount (in millions).

    Args:
        segment: Business-segment name (case-insensitive).
        year:    Fiscal year (e.g. 2015).

    Returns:
        Base capital-expenditure figure in millions of USD.
    """
    return get_base_capex(segment, year)


@_tool
def get_capex_adjustments_tool(segment: str, year: int, adj_type: Optional[str] = None) -> List[float]:
    """Return adjustment amounts (positive *or* negative) for a segment/year.

    Args:
        segment:   Business-segment name.
        year:      Fiscal year (e.g. 2015).
        adj_type:  Optional adjustment-category filter (e.g. "Reimbursement").
                    When *None*, all adjustment categories are returned.

    Returns:
        A list of adjustment amounts (millions of USD).  The list may be empty
        if no adjustments exist for the given criteria.
    """
    return get_capex_adjustments(segment, year, adj_type)


@_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic **sum** of the supplied numbers.

    Args:
        numbers: A list of floating-point values.

    Returns:
        The total (sum) of the values in *numbers*.
    """
    return sum_numbers(numbers)


@_tool
def average_tool(numbers: List[float]) -> float:
    """Return the arithmetic **mean** of the supplied numbers.

    Args:
        numbers: A non-empty list of floating-point values.

    Returns:
        The average (mean) value of the numbers provided.
    """
    return average(numbers)


@_tool
def compute_net_capex_tool(segment: str, year: int) -> float:
    """Return *base + adjustments* cap-ex for the segment/year (in millions).

    Args:
        segment: Business-segment name.
        year:    Fiscal year (e.g. 2015).

    Returns:
        Net capital-expenditure amount after adding (or subtracting) all
        adjustments to the base figure.
    """
    return compute_net_capex(segment, year)


@_tool
def list_quarterly_capex_tool(segment: str, year: int) -> List[Tuple[int, float]]:
    """Return quarterly cap-ex amounts.

    Args:
        segment: Business-segment name.
        year:    Fiscal year.

    Returns:
        A list of ``(quarter, amount)`` tuples for the specified segment/year.
        This tool is **not** required for the optimal solution – it merely adds
        a distractor option for the agent.
    """
    return list_quarterly_capex(segment, year)

###############################################################################
# Helper – builder for ToolCallingAgent                                      #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a ToolCallingAgent wired to the wrapped tools."""

    tool_registry: List[Tool] = [
        list_segments_tool,
        get_base_capex_tool,
        get_capex_adjustments_tool,
        sum_numbers_tool,
        average_tool,
        compute_net_capex_tool,
        list_quarterly_capex_tool,  # optional / distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,  # high verbosity helps with later debugging
        return_full_result=True,
    )

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – imperative style is OK for CLI scripts
    """Run the agent given a system-prompt file and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture reasoning + tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also come from env var)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (for Azure etc.)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute agent ---------------------------------------------
    agent = _build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m)
            for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
