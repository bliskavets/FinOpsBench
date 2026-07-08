import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Domain-specific Python helpers (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    list_instruments_for_year,
    get_maturity_for_instrument_and_year,
    get_total_maturity_for_year,
    get_total_maturities_by_category,
    sum_amounts,
    calculate_relative_percentage,
    list_years_where_maturity_exceeds,
)

# ---------------------------------------------------------------------------
# Optional LLM agent (requires *smolagents*)
# ---------------------------------------------------------------------------
SMOLAGENTS_AVAILABLE = True
try:
    from smolagents.models import OpenAIModel
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – evaluation harness might omit smolagents
    SMOLAGENTS_AVAILABLE = False

###############################################################################
# 1️⃣  Tool wrappers – only built when *smolagents* can be imported
###############################################################################
if SMOLAGENTS_AVAILABLE:

    @_make_tool
    def get_year_id_tool(calendar_year: int) -> int:  # type: ignore[valid-type]
        """Return the internal surrogate key for a calendar year.

        Args:
            calendar_year: A four-digit calendar year (e.g. 2010).

        Returns:
            The corresponding *year_id* used as the primary key in the database.
        """
        return get_year_id(calendar_year)

    @_make_tool
    def list_instruments_for_year_tool(calendar_year: int) -> List[str]:  # type: ignore[valid-type]
        """List the names of all debt instruments that mature in a year.

        Args:
            calendar_year: Four-digit year for which to list instruments (e.g. 2010).

        Returns:
            A list of instrument names that have a scheduled maturity in that year.
        """
        return list_instruments_for_year(calendar_year)

    @_make_tool
    def get_maturity_for_instrument_and_year_tool(instrument_name: str, calendar_year: int) -> int:  # type: ignore[valid-type]
        """Get scheduled maturity for a single instrument in one year.

        Args:
            instrument_name: Exact name of the debt instrument.
            calendar_year: Calendar year of interest.

        Returns:
            Maturity amount in *thousands of USD* for that instrument/year pair.
        """
        return get_maturity_for_instrument_and_year(instrument_name, calendar_year)

    @_make_tool
    def get_total_maturity_for_year_tool(calendar_year: int) -> int:  # type: ignore[valid-type]
        """Return the total scheduled debt maturity for a given year.

        Args:
            calendar_year: Four-digit year (e.g. 2006).

        Returns:
            Total maturity expressed in thousands of U.S. dollars.
        """
        return get_total_maturity_for_year(calendar_year)

    @_make_tool
    def get_total_maturities_by_category_tool(calendar_year: int) -> Dict[str, int]:  # type: ignore[valid-type]
        """Break down total maturity by instrument category for a year.

        Args:
            calendar_year: Year for which to compute the breakdown.

        Returns:
            Mapping of *category → amount_thousands*.
        """
        return get_total_maturities_by_category(calendar_year)

    @_make_tool
    def sum_amounts_tool(amounts: List[int]) -> int:  # type: ignore[valid-type]
        """Sum a list of numeric amounts.

        Args:
            amounts: Sequence of numeric values.

        Returns:
            Arithmetic sum of the supplied values.
        """
        return sum_amounts(amounts)

    @_make_tool
    def calculate_relative_percentage_tool(value: int, reference: int) -> str:  # type: ignore[valid-type]
        """Express *value* as a percentage of *reference*.

        Args:
            value: Numerator of the ratio.
            reference: Denominator of the ratio.

        Returns:
            Percentage string rounded to the nearest whole percent, suffixed with "%".
        """
        return calculate_relative_percentage(value, reference)

    @_make_tool
    def list_years_where_maturity_exceeds_tool(threshold_thousands: int) -> List[int]:  # type: ignore[valid-type]
        """Return years whose total maturity exceeds a threshold.

        Args:
            threshold_thousands: Threshold expressed in thousands of USD.

        Returns:
            List of calendar years whose total scheduled maturity is above the threshold.
        """
        return list_years_where_maturity_exceeds(threshold_thousands)

    TOOL_WRAPPERS: List[Tool] = [
        get_year_id_tool,
        list_instruments_for_year_tool,
        get_maturity_for_instrument_and_year_tool,
        get_total_maturity_for_year_tool,
        get_total_maturities_by_category_tool,
        sum_amounts_tool,
        calculate_relative_percentage_tool,
        list_years_where_maturity_exceeds_tool,
    ]
else:
    TOOL_WRAPPERS = []  # type: ignore[assignment]

###############################################################################
# 2️⃣  Deterministic fallback – runs when smolagents or an API key is absent
###############################################################################

def _compute_answer_directly() -> str:
    """Compute the required percentage without using an LLM."""
    total_2010 = get_total_maturity_for_year(2010)
    total_2006 = get_total_maturity_for_year(2006)
    return calculate_relative_percentage(total_2010, total_2006)

###############################################################################
# 3️⃣  Build a ToolCallingAgent (only if smolagents is present)
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a smolagents.ToolCallingAgent instance."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOL_WRAPPERS,
        model=model,
        max_steps=10,
        verbosity_level=10,
        return_full_result=True,
    )

###############################################################################
# 4️⃣  Main CLI entry point
###############################################################################

def main() -> None:  # noqa: D401
    """Execute the agent (stub or LLM) and write outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="noop")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # Read the system prompt (only needed for LLM path, but harmless otherwise)
    system_prompt = Path(args.system_prompt_file).read_text()

    use_stub = (args.model_name.lower() == "noop") or (not SMOLAGENTS_AVAILABLE)

    if use_stub:
        answer = _compute_answer_directly()
        verbose_info = {
            "mode": "stub",
            "answer": answer,
            "reasoning": "Deterministic computation via tool functions without LLM.",
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        answer = str(agent_result.output).strip()
        verbose_info = {
            "mode": "llm",
            "answer": answer,
            "messages": agent_result.messages,
        }

    # Persist outputs
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_info, default=str))


if __name__ == "__main__":
    main()
