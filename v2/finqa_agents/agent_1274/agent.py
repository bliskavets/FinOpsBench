import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for this script to run. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_net_cash_from_operations as _get_net_cash_from_operations,
    get_additions_to_properties as _get_additions_to_properties,
    calculate_difference as _calculate_difference,
    calculate_percentage as _calculate_percentage,
    get_calculated_cash_flow as _get_calculated_cash_flow,
    get_total_debt as _get_total_debt,                # distractor
    get_capital_expenditures as _get_capital_expenditures,  # distractor
)

###############################################################################
# Helper to register a function as a smolagents Tool while keeping its name
###############################################################################

def _wrap(fn):
    return make_tool(fn)


@_wrap
def list_available_years() -> List[int]:
    """Return all fiscal years present in the database.

    Returns:
        List[int]: A sorted list of fiscal years (e.g., ``[2010, 2011, 2012]``).
    """
    return _list_available_years()


@_wrap
def get_net_cash_from_operations(year: int) -> Optional[float]:
    """Fetch *net cash provided by operating activities* for a given year.

    Args:
        year (int): Fiscal year of interest (e.g., ``2013``).

    Returns:
        Optional[float]: Amount in millions of USD, or ``None`` if missing.
    """
    return _get_net_cash_from_operations(year)


@_wrap
def get_additions_to_properties(year: int) -> Optional[float]:
    """Fetch *additions to properties* for the specified fiscal year.

    Args:
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        Optional[float]: Amount in millions of USD, or ``None`` if missing.
    """
    return _get_additions_to_properties(year)


@_wrap
def calculate_difference(minuend: float, subtrahend: float) -> float:
    """Return ``minuend − subtrahend``.

    Args:
        minuend (float): The value to subtract *from*.
        subtrahend (float): The value that will be subtracted.

    Returns:
        float: The arithmetic difference.
    """
    return _calculate_difference(minuend, subtrahend)


@_wrap
def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """Return ``part / whole`` expressed as a formatted percentage string.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio.
        precision (int, optional): Decimal places to include. Defaults to ``2``.

    Returns:
        str: Percentage with the requested precision, suffixed by "%".
    """
    return _calculate_percentage(part, whole, precision)


@_wrap
def get_calculated_cash_flow(year: int) -> Optional[float]:
    """Compute the bespoke *cash flow* metric for a fiscal year.

    The scenario defines:

    ``cash flow = net cash from operations – additions to properties``

    Args:
        year (int): Fiscal year (e.g., ``2013``).

    Returns:
        Optional[float]: Cash-flow amount in millions of USD, or ``None`` if data is
        incomplete.
    """
    return _get_calculated_cash_flow(year)


# ------------------------- Distractor tools ----------------------------------

@_wrap
def get_total_debt(year: int) -> Optional[float]:
    """Retrieve *total debt* for the specified year.

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Total debt in millions USD, or ``None`` if unavailable.
    """
    return _get_total_debt(year)


@_wrap
def get_capital_expenditures(year: int) -> Optional[float]:
    """Retrieve *capital expenditures* for the year.

    Args:
        year (int): Fiscal year.

    Returns:
        Optional[float]: Capital expenditures in millions USD, or ``None`` if unavailable.
    """
    return _get_capital_expenditures(year)

###############################################################################
# Assemble the list of tools for the agent
###############################################################################

TOOLS = [
    list_available_years,
    get_net_cash_from_operations,
    get_additions_to_properties,
    calculate_difference,
    calculate_percentage,
    get_calculated_cash_flow,
    get_total_debt,           # distractor
    get_capital_expenditures, # distractor
]


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tools.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): API key for the backend, if required.
        api_base (str, optional): Alternative API URL (e.g., proxy).

    Returns:
        ToolCallingAgent: Agent capable of invoking the registered tools.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=15,
        verbosity_level=0,  # keep stdout clean; full trace saved separately
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point – matches evaluation harness expectations
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the cash-flow QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")

    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # Build & invoke agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # Persist artefacts
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())