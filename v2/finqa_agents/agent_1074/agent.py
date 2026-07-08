import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – *smolagents* (assumed pre-installed in evaluation env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n            pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our *augmented* toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_option_assumption_value,
    get_year_end_trading_date,
    get_closing_price_on_date,
    compute_dividend_per_share,
    # ––––– supplementary / distraction helpers –––––
    list_all_metrics_for_year,
    is_market_holiday,
    get_average_closing_price,
)

###############################################################################
#                      ─────────── TOOL WRAPPERS ───────────
###############################################################################
# Each Python helper is wrapped with `@_tool` so that *smolagents* can expose
# it to the LLM.  IMPORTANT:  The decorator validates the docstring and insists
# that every parameter is documented.  We therefore provide full Google-style
# docstrings below.
###############################################################################


@_tool
def get_option_assumption_value_tool(year: int, metric_name: str) -> float:
    """Return the numeric value of a given option-pricing *metric*.

    Args:
        year: Four-digit fiscal year (e.g., ``2010``).
        metric_name: Name of the metric – for example ``"dividend_yield"`` or
            ``"volatility"``.  The comparison is case-insensitive.

    Returns:
        The metric's value as a floating-point number.  Example: requesting
        ``(2010, "dividend_yield")`` will return ``0.7`` (meaning 0.7 %).
    """
    return get_option_assumption_value(year, metric_name)


@_tool
def get_year_end_trading_date_tool(year: int) -> str:
    """Return the final trading date recorded for *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2010``).

    Returns:
        A date string in ISO format (``YYYY-MM-DD``) representing the last
        trading day present in the *stock_prices* table for the supplied year.
    """
    return get_year_end_trading_date(year)


@_tool
def get_closing_price_on_date_tool(date_str: str) -> float:
    """Return the stock's closing price for a specific date.

    Args:
        date_str: Date in ISO ``YYYY-MM-DD`` format.

    Returns:
        Closing price (USD per share) as recorded in the database.
    """
    return get_closing_price_on_date(date_str)


@_tool
def compute_dividend_per_share_tool(stock_price: float, dividend_yield_pct: float) -> float:
    """Compute the dividend per share from price and yield.

    Args:
        stock_price: Share price in USD.
        dividend_yield_pct: Dividend yield expressed as a *percentage* (e.g.,
            pass ``0.7`` for 0.7 %).

    Returns:
        Dividend per share rounded to two decimal places.
    """
    return compute_dividend_per_share(stock_price, dividend_yield_pct)

# ──────────────────────  Supplementary / noise tools  ──────────────────────


@_tool
def list_all_metrics_for_year_tool(year: int) -> dict:
    """Return *all* option-assumption metrics for the supplied year.

    Args:
        year: Fiscal year of interest.

    Returns:
        A mapping from ``metric_name`` to numeric value.  Provided mainly to
        increase the agent's action space; not required for the optimal path.
    """
    return list_all_metrics_for_year(year)


@_tool
def is_market_holiday_tool(date_str: str) -> bool:
    """Tell whether ``date_str`` is listed as a market holiday.

    Args:
        date_str: Date in ISO ``YYYY-MM-DD`` format.

    Returns:
        ``True`` if the date is recorded in the *holidays* table, else ``False``.
    """
    return is_market_holiday(date_str)


@_tool
def get_average_closing_price_tool(year: int) -> float:
    """Return the *average* daily closing price during a given year.

    Args:
        year: Calendar year.

    Returns:
        Average closing price (USD).  If no data exist the function returns
        ``nan`` so the JSON schema remains consistent (always a float).
    """
    avg = get_average_closing_price(year)
    return float(avg) if avg is not None else float("nan")

###############################################################################
#                              Agent factory
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a *ToolCallingAgent* wired to the tool wrappers above.

    Args:
        model_name: Hugging-Face or OpenAI chat-model identifier.
        api_key:    API key (if required by the backend).
        api_base:   Alternative API base URL (optional).

    Returns:
        An instance of ``ToolCallingAgent`` ready for execution.
    """

    tool_objects: List = [
        # Essential tools for the shortest reasoning path
        get_option_assumption_value_tool,
        get_year_end_trading_date_tool,
        get_closing_price_on_date_tool,
        compute_dividend_per_share_tool,
        # Extras / distractors
        list_all_metrics_for_year_tool,
        is_market_holiday_tool,
        get_average_closing_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the verbose reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose reasoning trace (ensure JSON-serialisable)
    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
