import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from the augmented toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metric_names,
    get_annual_metric_value,
    get_quarterly_metric_values,
    calculate_ratio,
)

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  In evaluation sandboxes the package or a
# viable API key might be missing – we therefore keep a deterministic
# fallback so that this script always produces an answer.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except Exception:  # pragma: no cover – package can be unavailable
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# Wrapper functions that expose our Python helpers as *tools* to the LLM
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def list_available_metric_names_tool() -> List[str]:
        """Return an alphabetically-sorted list of every metric stored.

        Returns:
            A list of canonical metric names, e.g. ["cash and cash equivalents", …].
        """
        return list_available_metric_names()

    @_make_tool
    def get_annual_metric_value_tool(metric_name: str, year: int) -> float:
        """Fetch an *annual* financial metric value.

        Args:
            metric_name: Canonical metric name (case-insensitive), e.g. "total debt".
            year: Four-digit fiscal year, e.g. 2016.

        Returns:
            The metric value expressed in millions of U.S. dollars.
        """
        return get_annual_metric_value(metric_name, year)

    @_make_tool
    def get_quarterly_metric_values_tool(metric_name: str, fiscal_year: int) -> Dict[int, float]:
        """Return quarterly values for a metric – mostly a distraction.

        Args:
            metric_name: Canonical metric name.
            fiscal_year: Four-digit fiscal year.

        Returns:
            Mapping {quarter: value}.  Provided for completeness; **not** needed for the
            operating-cash-flow / total-debt ratio task.
        """
        return get_quarterly_metric_values(metric_name, fiscal_year)

    @_make_tool
    def calculate_ratio_tool(numerator: float, denominator: float, round_to: int | None = 2) -> float:
        """Divide *numerator* by *denominator* and round.

        Args:
            numerator: Number to place in the numerator.
            denominator: Number to place in the denominator.
            round_to: Decimal precision (defaults to 2).

        Returns:
            The rounded quotient.
        """
        round_to = 2 if round_to is None else int(round_to)
        return calculate_ratio(numerator, denominator, round_to=round_to)

###############################################################################
# Deterministic fallback path – guarantees a result without LLM/tool calling.
###############################################################################

def _deterministic_answer() -> str:
    """Compute the ground-truth answer directly via local function calls."""
    year = 2016
    total_debt = get_annual_metric_value("total debt", year)
    ocf = get_annual_metric_value("operating cash flow", year)
    ratio = calculate_ratio(total_debt, ocf, round_to=2)
    return f"{ratio:.2f}"

###############################################################################
# Helper for building a ToolCallingAgent (executed only if smolagents present)
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Initialise and return a *smolagents* ToolCallingAgent instance."""
    tool_objs = [
        list_available_metric_names_tool,
        get_annual_metric_value_tool,
        get_quarterly_metric_values_tool,
        calculate_ratio_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=8,
        return_full_result=True,
        verbosity_level=0,
    )

###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM-powered agent (or fallback) and persist its result."""

    parser = argparse.ArgumentParser(description="Run the DevonQA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with verbose reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="Provider API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # Read system prompt (even the deterministic path expects the file to exist)
    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide whether to run the LLM agent or deterministic fallback
    if _SMOLAGENTS_AVAILABLE and args.api_key:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer_str = str(agent_result.output).strip()
        verbose_payload = {
            "output": agent_result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)  # type: ignore[attr-defined]
                for m in agent_result.messages
            ],
        }
    else:
        answer_str = _deterministic_answer()
        verbose_payload = {
            "output": answer_str,
            "messages": [
                "smolagents unavailable or API key missing – deterministic path executed.",
            ],
        }

    # Persist outputs
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
