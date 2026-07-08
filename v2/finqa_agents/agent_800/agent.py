import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents) ---------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset) --------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_companies,
    list_dividend_types,
    list_dividend_years,
    get_dividend_amount,
    get_total_dividend_for_period,
    list_dividend_announcements,
)

# Deterministic reference plan (for mock mode) ------------------------------
from correct_plan_augmented import compute_total_dividend

###############################################################################
#                             Tool wrappers                                   #
###############################################################################

@_make_tool
def search_companies_tool(keyword: str) -> List[Dict[str, str]]:
    """Search for companies whose *name* contains a keyword.

    Args:
        keyword: Free-text fragment to look for inside company names. The
            search is case-insensitive and supports partial matches (SQL LIKE).

    Returns:
        A list of dictionaries – each with keys ``ticker`` and ``name`` – for
        all matching companies sorted alphabetically by name.
    """
    return search_companies(keyword)


@_make_tool
def list_dividend_types_tool(ticker: str) -> List[str]:
    """Return the distinct dividend *types* that exist for a company.

    Args:
        ticker: Stock-ticker symbol (e.g. ``"RSG"``). Comparison is
            case-insensitive.

    Returns:
        Alphabetically-sorted list of dividend types such as ``"cash"``,
        ``"stock"`` or ``"special"``. If the ticker is unknown, the list is
        empty.
    """
    return list_dividend_types(ticker)


@_make_tool
def list_dividend_years_tool(ticker: str, dividend_type: str = "cash") -> List[int]:
    """List fiscal years that contain a given dividend *type* for a company.

    Args:
        ticker: Stock-ticker symbol (case-insensitive).
        dividend_type: The dividend flavour to filter on. Defaults to
            ``"cash"``.

    Returns:
        Ascending list of fiscal-year integers. Returns an empty list if no
        matching rows are found.
    """
    return list_dividend_years(ticker, dividend_type)


@_make_tool
def get_dividend_amount_tool(ticker: str, year: int, dividend_type: str = "cash") -> Optional[float]:
    """Fetch one dividend amount from the database.

    Args:
        ticker: Stock-ticker symbol.
        year: Fiscal year of interest (e.g. ``2018``).
        dividend_type: Dividend flavour (default ``"cash"``).

    Returns:
        The dividend amount *in millions USD* if found, otherwise ``None``.
    """
    return get_dividend_amount(ticker, year, dividend_type)


@_make_tool
def get_total_dividend_for_period_tool(
    ticker: str,
    start_year: int,
    end_year: int,
    dividend_type: str = "cash",
) -> float:
    """Aggregate dividend amounts for a contiguous period.

    Args:
        ticker: Stock-ticker symbol.
        start_year: First year (inclusive).
        end_year: Last year (inclusive).
        dividend_type: Dividend flavour to aggregate (default ``"cash"``).

    Returns:
        Total dividend amount – in millions USD – over the specified interval.
        If no rows match, returns ``0.0``.
    """
    return get_total_dividend_for_period(ticker, start_year, end_year, dividend_type)


@_make_tool
def list_dividend_announcements_tool(ticker: str) -> List[Dict[str, Any]]:
    """Retrieve per-share dividend announcements (distractor tool).

    Args:
        ticker: Stock-ticker symbol.

    Returns:
        Chronologically-sorted list of dictionaries with keys
        ``announcement_date`` (ISO string) and ``dividend_per_share``. Returns
        an empty list if the ticker has no announcements.
    """
    return list_dividend_announcements(ticker)


###############################################################################
#                         Agent construction helper                           #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to the finance-dividend tools."""

    tools: List[Tool] = [
        search_companies_tool,
        list_dividend_types_tool,
        list_dividend_years_tool,
        get_dividend_amount_tool,
        get_total_dividend_for_period_tool,
        list_dividend_announcements_tool,  # intentional distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


###############################################################################
#                               Utilities                                     #
###############################################################################

def _serialise_messages(raw_messages: List[Any]) -> List[Dict[str, str]]:
    """Convert ChatMessage objects into JSON-serialisable dictionaries."""
    serialised: List[Dict[str, str]] = []
    for msg in raw_messages:
        if hasattr(msg, "dict"):
            d = msg.dict()
            serialised.append({"role": d.get("role", ""), "content": d.get("content", "")})
        else:
            serialised.append({"role": getattr(msg, "role", ""), "content": getattr(msg, "content", str(msg))})
    return serialised


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the dividend QA agent (or deterministic *mock* shortcut)."""

    parser = argparse.ArgumentParser(description="Run the dividend-question agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier (OpenAI style)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Execute deterministic path (mock) or LLM path ----------------------
    if args.model_name.lower() == "mock":
        answer_val = compute_total_dividend()
        answer_str = ("{:.1f}" if answer_val % 1 else "{:.0f}").format(answer_val)
        verbose_payload = {"mode": "mock", "answer": answer_str}
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_str = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "messages": _serialise_messages(result.messages),
            "final_output": answer_str,
        }

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    sys.exit(main())