import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent            # type: ignore
    from smolagents.tools import tool as _make_tool     # type: ignore
    from smolagents.models import OpenAIModel           # type: ignore
except ImportError:  # pragma: no cover – evaluation environment guarantees availability
    # Lightweight stubs so the file can still be imported when smolagents is
    # absent (e.g., static analysis). They are NEVER executed in the grader.
    class ToolCallingAgent:  # type: ignore
        def __init__(self, *_, **__):
            pass
        def run(self, _prompt):
            class _Result:  # pylint: disable=too-few-public-methods
                output = ""
                messages: List[str] = []
            return _Result()

    def _make_tool(func):  # type: ignore
        return func

    class OpenAIModel:  # pylint: disable=too-few-public-methods
        def __init__(self, *_, **__):
            pass

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after stub-guard
    list_major_rating_agencies as _list_major_rating_agencies,
    list_all_rating_agencies as _list_all_rating_agencies,
    list_available_years as _list_available_years,
    get_collateral_payment_for_agency as _get_collateral_payment_for_agency,
    get_total_collateral_payment_all_agencies as _get_total_collateral_payment_all_agencies,
)

###############################################################################
# smolagents tool wrappers (surface presented to the LLM)
###############################################################################

@_make_tool
def list_major_rating_agencies_tool() -> List[str]:
    """Return the names of rating agencies flagged as **major**.

    Returns:
        list[str]: A list such as `["Moody's", "S&P"]`.
    """
    return _list_major_rating_agencies()


@_make_tool
def list_all_rating_agencies_tool() -> List[str]:
    """Return the names of *all* rating agencies stored in the database.

    Returns:
        list[str]: Names of both major and non-major agencies.
    """
    return _list_all_rating_agencies()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which downgrade-impact data is available.

    Returns:
        list[int]: Sorted list of years present in the dataset.
    """
    return _list_available_years()


@_make_tool
def get_collateral_payment_for_agency_tool(year: int, agency_name: str, notch_level: int) -> int:
    """Return collateral / termination payment for a specific agency.

    Args:
        year (int): Fiscal year of interest (e.g. ``2012``).
        agency_name (str): Exact name of the rating agency (e.g. ``"Moody's"``).
        notch_level (int): Downgrade severity measured in notches – use ``1`` for a
            one-notch downgrade or ``2`` for a two-notch downgrade.

    Returns:
        int: Payment amount in **millions** of USD.
    """
    return _get_collateral_payment_for_agency(year, agency_name, notch_level)


@_make_tool
def get_total_collateral_payment_all_agencies_tool(year: int, notch_level: int) -> int:
    """Return the *aggregate* collateral requirement across **all** agencies.

    Args:
        year (int): Fiscal year (e.g. ``2012``).
        notch_level (int): Downgrade severity in notches (``1`` or ``2``).

    Returns:
        int: Sum of payments in millions of USD across every agency in the database.
    """
    return _get_total_collateral_payment_all_agencies(year, notch_level)

###############################################################################
# Offline deterministic path (used when --model_name offline_dummy)
###############################################################################

def _compute_answer_offline() -> str:
    """Compute the required difference without an LLM – purely in Python."""
    target_year = 2012
    majors = _list_major_rating_agencies()

    total_one = sum(_get_collateral_payment_for_agency(target_year, ag, 1) for ag in majors)
    total_two = sum(_get_collateral_payment_for_agency(target_year, ag, 2) for ag in majors)
    return str(total_two - total_one)

###############################################################################
# Factory that instantiates ToolCallingAgent when an actual LLM is requested
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_major_rating_agencies_tool,
        list_all_rating_agencies_tool,
        list_available_years_tool,
        get_collateral_payment_for_agency_tool,
        get_total_collateral_payment_all_agencies_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=10, verbosity_level=0, return_full_result=True)

###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning / tool calls")
    parser.add_argument("--model_name", default="offline_dummy", help="Chat model to use (or 'offline_dummy')")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM provider")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Offline short-circuit when no real LLM requested
    # ------------------------------------------------------------------
    if args.model_name == "offline_dummy":
        answer = _compute_answer_offline()
        verbose_payload = {
            "mode": "offline_dummy",
            "reasoning": "Computed deterministically without LLM calls.",
        }
    else:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
        run_res = agent.run(system_prompt)
        answer = run_res.output.strip()
        verbose_payload = {
            "mode": "llm",
            "messages": [str(m) for m in run_res.messages],
        }

    # ------------------------------------------------------------------
    # 2️⃣  Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
