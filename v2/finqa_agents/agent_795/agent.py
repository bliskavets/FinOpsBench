import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents (OpenAI-style function-calling helpers)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as err:  # pragma: no cover – eval environment *must* have it
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it via\n"
        "`pip install smolagents` before running.  Original error: " + str(err)
    )

# ---------------------------------------------------------------------------
# Domain-specific helper functions (import our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_end_outstanding_shares,
    compute_difference,
    calculate_percentage,
    truncate_to_integer,
    list_quarterly_balances,
    get_share_events,
)

###############################################################################
# Tool wrappers – exposed to the LLM.  Docstrings MUST document *all* params.
###############################################################################


@_tool
def get_year_end_outstanding_shares_tool(year: int) -> int:  # noqa: D401
    """Return the official number of shares outstanding on 31-Dec of *year*.

    Args:
        year: Calendar year for which the 31-Dec share count is requested.

    Returns:
        The number of shares outstanding (integer).
    """
    return get_year_end_outstanding_shares(year)


@_tool
def compute_difference_tool(start_value: int, end_value: int) -> int:  # noqa: D401
    """Return **end_value − start_value**.

    Args:
        start_value: Beginning value.
        end_value:   Ending value.

    Returns:
        The arithmetic difference between *end_value* and *start_value*.
    """
    return compute_difference(start_value, end_value)


@_tool
def calculate_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Calculate a percentage (100 × part / whole).

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation; must not be zero.

    Returns:
        The computed percentage value.
    """
    return calculate_percentage(part, whole)


@_tool
def truncate_to_integer_tool(value: float) -> int:  # noqa: D401
    """Drop the fractional component of *value* (i.e. floor for positives).

    Args:
        value: A floating-point number.

    Returns:
        The integer part of *value*.
    """
    return truncate_to_integer(value)

# ---------------------------------------------------------------------------
# Distraction / supplementary tools – **not required** for the optimal plan.
# ---------------------------------------------------------------------------


@_tool
def list_quarterly_balances_tool(year: int) -> List[Dict]:  # noqa: D401
    """Return *noisy* quarterly share balances for *year* (decoy data).

    Args:
        year: Calendar year (e.g., 2012).

    Returns:
        A list with quarterly balance dictionaries.
    """
    return list_quarterly_balances(year)


@_tool
def get_share_events_tool(year: int, event_type: Optional[str] = None) -> List[Dict]:  # noqa: D401
    """Return synthetic share-event records (issue, buyback, etc.).

    Args:
        year:       Calendar year to filter on.
        event_type: Optional event-type filter (e.g., "issue").

    Returns:
        A list of event dictionaries.
    """
    return get_share_events(year, event_type)

###############################################################################
# Helper – build a ToolCallingAgent wired to the above wrappers
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent instance."""

    tool_objects = [
        get_year_end_outstanding_shares_tool,
        compute_difference_tool,
        calculate_percentage_tool,
        truncate_to_integer_tool,
        # decoys
        list_quarterly_balances_tool,
        get_share_events_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the LLM agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)  # ToolAgentResult

    final_answer: str = result.output.strip()

    verbose_payload = {
        "answer": final_answer,
        "messages": result.messages,  # already plain-python dicts
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
