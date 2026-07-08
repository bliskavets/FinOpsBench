import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_quarterly_operating_income,
    get_consolidated_quarterly_operating_income,
    sum_numbers,
    calculate_percentage,
    # Distraction / non-essential utilities
    get_segment_quarterly_revenue,
    get_segment_quarterly_marketing_expense,
)

###############################################################################
# Tool wrappers – expose Python helpers to the LLM via *smolagents*
###############################################################################


@_make_tool
def get_segment_quarterly_operating_income_tool(segment_name: str, year: int) -> List[float]:
    """Return the quarterly operating-income figures for a business segment.

    Args:
        segment_name: Human-readable segment name (e.g., "north america").
        year: Fiscal year for which the data are requested (e.g., ``2016``).

    Returns:
        A list with **four** floats representing Q1–Q4 operating income, each
        expressed in *thousands of USD*.
    """

    return get_segment_quarterly_operating_income(segment_name, year)


@_make_tool
def get_consolidated_quarterly_operating_income_tool(year: int) -> List[float]:
    """Return company-wide consolidated quarterly operating-income figures.

    Args:
        year: Fiscal year for which the consolidated data are requested.

    Returns:
        A list with four floats – Q1 through Q4 operating income (thousands of
        USD) at the consolidated level.
    """

    return get_consolidated_quarterly_operating_income(year)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values to be added together.

    Returns:
        Sum of *values* as a float.
    """

    return sum_numbers(values)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to include in the formatted output.

    Returns:
        Percentage formatted as a string, suffixed with the % sign (e.g.,
        "97.8%").
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Distractor tools – these are *not* required for the optimal solution path
###############################################################################


@_make_tool
def get_segment_quarterly_revenue_tool(segment_name: str, year: int) -> List[float]:
    """Return quarterly *revenue* figures for a segment (distractor).

    Args:
        segment_name: Segment name (case-insensitive).
        year: Fiscal year of interest.

    Returns:
        List with four floats representing revenue (thousands of USD) for Q1–Q4.
    """

    return get_segment_quarterly_revenue(segment_name, year)


@_make_tool
def get_segment_quarterly_marketing_expense_tool(segment_name: str, year: int) -> List[float]:
    """Return quarterly marketing-expense figures for a segment (distractor).

    Args:
        segment_name: Segment name (case-insensitive).
        year: Fiscal year of interest.

    Returns:
        List with four floats representing marketing expenses (thousands of USD)
        for Q1–Q4.
    """

    return get_segment_quarterly_marketing_expense(segment_name, year)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble and return a *smolagents* ``ToolCallingAgent`` wired to tools."""

    tools = [
        get_segment_quarterly_operating_income_tool,
        get_consolidated_quarterly_operating_income_tool,
        sum_numbers_tool,
        calculate_percentage_tool,
        # Distractors afterwards
        get_segment_quarterly_revenue_tool,
        get_segment_quarterly_marketing_expense_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run agent and persist outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var also works)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
