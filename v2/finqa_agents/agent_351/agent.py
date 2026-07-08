import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple, Any

from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific tool functions that live in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_current_maturities_amount,
    get_total_long_term_debt_maturities,
    list_debt_instruments,
    get_schedule_for_instrument,
    aggregate_due_by_year,
    get_total_due_in_year,
    get_weighted_average_interest_rate,
    get_commitment_fee_rate_bps,
    query_rate_grid,
)

###############################################################################
#                    ╔════════ TOOL WRAPPERS ════════╗                       #
# We expose every underlying Python function as a JSON-schema compliant       #
# smolagents *Tool*.  If the function has parameters we wrap it in a thin     #
# proxy so that the docstring advertises argument types clearly.              #
###############################################################################

# ---------- CORE TOOLS (no arguments) ---------------------------------------
get_current_maturities_amount_tool = _make_tool(get_current_maturities_amount)
get_total_long_term_debt_maturities_tool = _make_tool(get_total_long_term_debt_maturities)
list_debt_instruments_tool = _make_tool(list_debt_instruments)
aggregate_due_by_year_tool = _make_tool(aggregate_due_by_year)
get_commitment_fee_rate_bps_tool = _make_tool(get_commitment_fee_rate_bps)

# ---------- WRAPPED TOOLS (functions that take parameters) ------------------

@_make_tool
def get_schedule_for_instrument_tool(instrument_code: str) -> List[Tuple[int, int]]:
    """Return the amortisation schedule for a single debt instrument.

    Args:
        instrument_code (str): Unique code of the instrument (e.g. "TL_A").
    Returns:
        List[Tuple[int, int]]: (fiscal_year, due_thousands) rows ordered by year.
    """
    return get_schedule_for_instrument(instrument_code)


@_make_tool
def get_total_due_in_year_tool(fiscal_year: int) -> int:
    """Return the *aggregate* amount of long-term debt due in a given year.

    Args:
        fiscal_year (int): Four-digit calendar year (e.g. 2019).
    Returns:
        int: Total due (in thousands) in that year.
    """
    return get_total_due_in_year(fiscal_year)


@_make_tool
def get_weighted_average_interest_rate_tool(year: int) -> float:
    """Return the weighted-average interest rate for a specified fiscal year.

    Args:
        year (int): 2015 or 2016.
    Returns:
        float: Interest rate expressed as a percentage, e.g. 1.6 for 1.6 %.
    """
    return get_weighted_average_interest_rate(year)


@_make_tool
def query_rate_grid_tool(leverage_ratio: float) -> Tuple[int, int]:
    """Return (libor_margin_bps, base_rate_margin_bps) for a leverage ratio.

    Args:
        leverage_ratio (float): Consolidated leverage ratio (Debt / EBITDA).
    Returns:
        Tuple[int, int]: Margins in basis points.
    """
    return query_rate_grid(leverage_ratio)

###############################################################################
#                               AGENT FACTORY                                 #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired up with all tools."""

    tool_objs = [
        # Core tools (direct path)
        get_current_maturities_amount_tool,
        get_total_long_term_debt_maturities_tool,
        # Supporting / alternative path tools
        list_debt_instruments_tool,
        get_schedule_for_instrument_tool,
        aggregate_due_by_year_tool,
        get_total_due_in_year_tool,
        # Distraction tools
        get_weighted_average_interest_rate_tool,
        get_commitment_fee_rate_bps_tool,
        query_rate_grid_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
#                                CLI DRIVER                                   #
###############################################################################

def _serialize_run_result(result: Any) -> dict:
    """Convert smolagents RunResult into a JSON-serialisable dict.

    The public API of smolagents does not guarantee a `to_dict()` method.  We
    therefore fall back to grabbing the `__dict__` attribute if it exists, or
    finally to `str(result)`.
    """
    if hasattr(result, "__dict__"):
        payload = result.__dict__.copy()
        # Ensure values are serialisable
        return {k: (v if isinstance(v, (str, int, float, list, dict)) else str(v)) for k, v in payload.items()}
    # Last-ditch — just stringify everything
    return {"raw_result": str(result)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the long-term-debt QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="LLM provider API base URL")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ---------------------------------------------------------------------
    # Final short answer (trim whitespace newlines, just in case)
    Path(args.output).write_text(run_result.output.strip())

    # Verbose output
    verbose_dict = _serialize_run_result(run_result)
    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2, default=str))


if __name__ == "__main__":
    main()
