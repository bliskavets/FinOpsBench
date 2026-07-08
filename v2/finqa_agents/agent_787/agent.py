import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – the eval infra installs it
    raise ImportError(
        "The 'smolagents' package is required. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_id,
    list_periods_in_quarter,
    get_period_id,
    get_shares_purchased,
    get_total_shares_in_quarter,
    calculate_percentage,
    get_stock_price_on,
    get_average_price_for_period,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each decorated so that *smolagents* can introspect the
# signature.  IMPORTANT: the docstrings **must** include an "Args:" section
# with every parameter listed; otherwise smolagents raises an error while
# building the JSON schema for tool use.
# ---------------------------------------------------------------------------


@_make_tool
def get_quarter_id_tool(year: int, quarter: int) -> int:  # noqa: D401
    """Return the internal primary-key ID for a calendar *quarter*.

    Args:
        year: 4-digit calendar year (e.g. 2016).
        quarter: Calendar quarter number (1-4).

    Returns:
        Integer primary-key that identifies the requested quarter in the DB.
    """

    return get_quarter_id(year, quarter)


@_make_tool
def list_periods_in_quarter_tool(quarter_id: int) -> List[str]:  # noqa: D401
    """List human-readable period labels that belong to *quarter_id*.

    Args:
        quarter_id: Surrogate key returned by ``get_quarter_id_tool``.

    Returns:
        Ordered list of period labels (e.g. "Oct. 1 through Oct. 31").
    """

    return list_periods_in_quarter(quarter_id)


@_make_tool
def get_period_id_tool(quarter_id: int, month_abbr: str) -> int:  # noqa: D401
    """Return the *period.id* for *month_abbr* within *quarter_id*.

    Args:
        quarter_id: Surrogate key for the quarter.
        month_abbr: Three-letter month abbreviation ("Oct", "Nov", "Dec").

    Returns:
        Integer ID of the matching period row.
    """

    return get_period_id(quarter_id, month_abbr)


@_make_tool
def get_shares_purchased_tool(period_id: int) -> int:  # noqa: D401
    """Return the exact number of shares repurchased for *period_id*.

    Args:
        period_id: Surrogate key for a specific period row.

    Returns:
        Integer count of shares purchased in that period.
    """

    return get_shares_purchased(period_id)


@_make_tool
def get_total_shares_in_quarter_tool(quarter_id: int) -> int:  # noqa: D401
    """Return the total shares repurchased across an entire quarter.

    Args:
        quarter_id: Surrogate key for the quarter.

    Returns:
        Integer total of shares bought in that quarter.
    """

    return get_total_shares_in_quarter(quarter_id)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, rounded: bool = True) -> str:  # noqa: D401
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        rounded: If ``True`` (default) round to nearest whole number; otherwise
            keep two-decimal precision.

    Returns:
        Percentage string such as ``"34%"`` or ``"33.98%"``.
    """

    return calculate_percentage(part, whole, rounded)


# ---------------------------------------------------------------------------
# Distractor tools – not required for the optimal solution but exposed to the
# agent nevertheless.
# ---------------------------------------------------------------------------


@_make_tool
def get_stock_price_on_tool(iso_date: str) -> float:  # noqa: D401
    """Return the closing stock price for *iso_date* (YYYY-MM-DD).

    Args:
        iso_date: ISO-formatted calendar date (e.g. ``"2016-12-15"``).

    Returns:
        Floating-point closing share price.
    """

    return get_stock_price_on(iso_date)


@_make_tool
def get_average_price_for_period_tool(period_id: int) -> Optional[float]:  # noqa: D401
    """Return the average price paid per share in *period_id*.

    Args:
        period_id: Surrogate key that identifies a specific period row.

    Returns:
        Average price as ``float`` or ``None`` if not recorded.
    """

    return get_average_price_for_period(period_id)


# ---------------------------------------------------------------------------
# Helper – build a fully wired ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* with all wrappers registered.

    Args:
        model_name: Identifier for the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI API key (may be ``None`` if supplied via env var).
        api_base: Optional non-default OpenAI endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for `.run()`.
    """

    toolset = [
        get_quarter_id_tool,
        list_periods_in_quarter_tool,
        get_period_id_tool,
        get_shares_purchased_tool,
        get_total_shares_in_quarter_tool,
        calculate_percentage_tool,
        get_stock_price_on_tool,
        get_average_price_for_period_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """CLI entry-point – runs the agent and stores its outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Custom OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    trace = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(trace.output.strip())

    verbose_payload = {
        "output": trace.output,
        "messages": [str(m) for m in trace.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
