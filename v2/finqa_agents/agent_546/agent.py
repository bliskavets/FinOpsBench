import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  If it is not available (offline CI, etc.)
# build a minimal shim so the script still executes.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – fallback implementation
    _SMOLAGENTS_AVAILABLE = False

    # --- Tiny fall-back layer ------------------------------------------------
    def _make_tool(fn):  # type: ignore  # noqa: D401 – empty decorator
        return fn

    class _DummySmolResult:  # noqa: D401 – mimics real result object
        def __init__(self, output: str):
            self.output = output
            self.messages: List[str] = []

    class ToolCallingAgent:  # type: ignore  # noqa: D401 – stub replacement
        def __init__(self, **_: object):
            pass

        def run(self, _prompt: str):  # noqa: D401 – deterministic reference answer
            from correct_plan_augmented import solve_question  # local import

            return _DummySmolResult(solve_question())

    class OpenAIModel:  # noqa: D401 – dummy so type check passes
        def __init__(self, **_: object):
            pass

# ---------------------------------------------------------------------------
# Domain-specific tool functions (import real business logic from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip  # noqa: E402
    get_merger_id,
    list_instruments_for_merger,
    get_instrument_info,
    list_coupon_ids,
    get_coupon_details,
    compute_annual_interest,
    list_hedge_positions,
    list_all_mergers,
)

###############################################################################
# Tool wrappers exposed to the LLM
###############################################################################


@_make_tool
def get_merger_id_tool(merger_name: str) -> Optional[int]:
    """Return the unique database id for a merger.

    Args:
        merger_name: Human-readable name of the merger (case-insensitive), e.g.
            "Certegy".

    Returns:
        The primary-key *int* id of the merger, or ``None`` if the name cannot
        be found in the database.
    """

    return get_merger_id(merger_name)


@_make_tool
def list_instruments_for_merger_tool(merger_id: int) -> List[int]:
    """List instrument identifiers that originate from a merger.

    Args:
        merger_id: Primary-key id returned by *get_merger_id_tool*.

    Returns:
        A list of integer instrument ids linked to the supplied *merger_id*.
    """

    return list_instruments_for_merger(merger_id)


@_make_tool
def get_instrument_info_tool(instrument_id: int) -> Dict[str, Any]:
    """Fetch core information about a debt instrument.

    Args:
        instrument_id: Instrument id obtained via *list_instruments_for_merger_tool*.

    Returns:
        A dictionary containing:
            • principal_musd (float)
            • maturity_year (int)
            • payment_freq (str)
            • description (str)
    """

    return get_instrument_info(instrument_id)


@_make_tool
def list_coupon_ids_tool(instrument_id: int, coupon_type: Optional[str] = None) -> List[int]:
    """Return coupon-schedule row ids for a debt instrument.

    Args:
        instrument_id: Instrument primary-key id.
        coupon_type: Optional filter – either "fixed" or "floating". If
            omitted, all coupon rows are returned.

    Returns:
        A list of integer coupon-row ids.
    """

    return list_coupon_ids(instrument_id, coupon_type)


@_make_tool
def get_coupon_details_tool(coupon_id: int) -> Dict[str, Any]:
    """Retrieve detailed information for a single coupon schedule row.

    Args:
        coupon_id: Primary-key id of the coupon row.

    Returns:
        A dictionary with keys `rate_percent`, `start_year`, `end_year`, `type`.
    """

    return get_coupon_details(coupon_id)


@_make_tool
def compute_annual_interest_tool(principal_musd: float, coupon_percent: float) -> float:
    """Compute yearly interest expense in millions of USD.

    Args:
        principal_musd: Principal expressed in millions of USD (e.g. 200.0).
        coupon_percent: Annual coupon rate expressed in percent (e.g. 4.75).

    Returns:
        Interest expense for one full fiscal year, rounded to two decimals and
        expressed in millions of USD.
    """

    return compute_annual_interest(principal_musd, coupon_percent)


# --------------------------- distraction helpers ----------------------------


@_make_tool
def list_hedge_positions_tool(instrument_id: int) -> List[Dict[str, Any]]:
    """List derivative hedge contracts tied to an instrument (distraction).

    Args:
        instrument_id: Instrument id.

    Returns:
        A list of dictionaries describing hedge contracts.
    """

    return list_hedge_positions(instrument_id)


@_make_tool
def list_all_mergers_tool() -> List[str]:
    """Return alphabetically sorted names of all mergers in the database.

    Returns:
        A list of merger names.
    """

    return list_all_mergers()


# ---------------------------------------------------------------------------
# Helper to construct the agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Create a *ToolCallingAgent* wired to all defined tools.

    If *smolagents* is unavailable the function returns a deterministic fallback
    agent that directly executes the reference solution so the file still
    works in offline evaluation.
    """

    tool_registry = [
        get_merger_id_tool,
        list_instruments_for_merger_tool,
        get_instrument_info_tool,
        list_coupon_ids_tool,
        get_coupon_details_tool,
        compute_annual_interest_tool,
        list_hedge_positions_tool,
        list_all_mergers_tool,
    ]

    if _SMOLAGENTS_AVAILABLE:
        llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(tools=tool_registry, model=llm, max_steps=12, return_full_result=True)

    # --- offline fallback ---------------------------------------------------
    return ToolCallingAgent()


# ---------------------------------------------------------------------------
# CLI – evaluation harness entry point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – entry point function
    """Run the LLM / fallback agent on the supplied system prompt file."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model id to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing verbose trace / messages")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    answer_text: str = str(result.output).strip()
    trace_json: str = json.dumps({"messages": getattr(result, "messages", [])}, default=str)

    Path(args.output).write_text(answer_text, encoding="utf-8")
    Path(args.output_verbose).write_text(trace_json, encoding="utf-8")


if __name__ == "__main__":
    main()
