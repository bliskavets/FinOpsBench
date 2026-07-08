import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific (augmented) tool functions.
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_quarter as _lookup_quarter,
    fetch_price_for_quarter as _fetch_price_for_quarter,
    fetch_daily_closing_price as _fetch_daily_closing_price,
    calculate_percentage_growth as _calculate_percentage_growth,
    calculate_absolute_change as _calculate_absolute_change,  # decoy
)

###############################################################################
# Tool wrappers exposed to the LLM.  Every function MUST include type hints   #
# (both for parameters *and* return value) so that smolagents can build the    #
# JSON schema automatically.                                                   #
###############################################################################


@_make_tool
def lookup_quarter(year: int, quarter_label: str) -> Dict[str, Any]:
    """Return metadata for a specific calendar quarter.

    Args:
        year (int): Four-digit calendar year (e.g., ``2006``).
        quarter_label (str): One of ``"Q1"``, ``"Q2"``, ``"Q3"``, ``"Q4"``.

    Returns:
        dict: Mapping with keys ``id``, ``year``, ``quarter_label``,
        ``start_date`` and ``end_date``.
    """

    return _lookup_quarter(year, quarter_label)


@_make_tool
def fetch_price_for_quarter(quarter_id: int, share_class_symbol: str, stat: str = "high") -> float:
    """Return the *high* (default) or *low* price for a share class within a quarter.

    Args:
        quarter_id (int): Primary-key value obtained from :pyfunc:`lookup_quarter`.
        share_class_symbol (str): Stock class symbol, e.g., ``"A"``.
        stat (str, optional): Either ``"high"`` or ``"low"``. Defaults to ``"high"``.

    Returns:
        float: Requested price value.
    """

    return _fetch_price_for_quarter(quarter_id, share_class_symbol, stat=stat)


@_make_tool
def fetch_daily_closing_price(trade_date: str, share_class_symbol: str) -> float:
    """Return the closing price for a share class on a specific date.

    Args:
        trade_date (str): ISO-formatted trade date (``YYYY-MM-DD``).
        share_class_symbol (str): Stock class symbol, e.g., ``"A"``.

    Returns:
        float: Closing share price.
    """

    return _fetch_daily_closing_price(trade_date, share_class_symbol)


@_make_tool
def calculate_percentage_growth(initial_price: float, final_price: float, precision: int = 1) -> float:
    """Calculate the percentage growth between two prices.

    Args:
        initial_price (float): Starting price.
        final_price (float): Ending price.
        precision (int, optional): Decimal places to round to. Defaults to ``1``.

    Returns:
        float: Percentage growth rounded to *precision* decimals.
    """

    return _calculate_percentage_growth(initial_price, final_price, precision=precision)


# Decoy tool – not needed for optimal reasoning path, but exposed nonetheless.
@_make_tool
def calculate_absolute_change(initial_price: float, final_price: float) -> float:
    """Return the absolute (non-percentage) change between two prices.

    Args:
        initial_price (float): Starting price.
        final_price (float): Ending price.

    Returns:
        float: Absolute change rounded to two decimals.
    """

    return _calculate_absolute_change(initial_price, final_price)


# ---------------------------------------------------------------------------
# Helper to instantiate the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *smolagents* ToolCallingAgent wired with our tools."""

    tool_fns: List = [
        lookup_quarter,
        fetch_price_for_quarter,
        fetch_daily_closing_price,
        calculate_percentage_growth,
        calculate_absolute_change,  # decoy
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_fns,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the share-price growth QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed reasoning logs")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip())
    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
