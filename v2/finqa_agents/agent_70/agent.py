import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in the eval runtime
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tools coming from our augmented environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    # Essential tools for the optimal reasoning chain
    get_security_id_by_ticker,
    list_year_end_dates_for_security,
    get_year_end_value,
    compute_percent_change,
    # Additional, deliberately noisy helpers
    list_all_tickers,
    get_sector_of_security,
    list_indices,
    list_constituents_of_index,
    list_corporate_actions,
)

###############################################################################
# smolagents-compatible wrappers                                              #
#                                                                             #
# IMPORTANT ➜  The smolagents JSON-schema generator requires that every        #
# argument appearing in the signature is documented under an **Args:**        #
# section (Google-style docstring) or a **Parameters** section (NumPy-style).  #
# We therefore follow Google style below.                                      #
###############################################################################


@_make_tool
def get_security_id_by_ticker_tool(ticker: str) -> int:
    """Return the internal numeric identifier for an equity ticker.

    Args:
        ticker: The security’s ticker symbol (e.g. "DISCA").

    Returns:
        The primary-key *security_id* associated with the ticker in the
        database.
    """
    return get_security_id_by_ticker(ticker)


@_make_tool
def list_year_end_dates_for_security_tool(security_id: int) -> List[str]:
    """List all recorded 31-December dates for a security.

    Args:
        security_id: Numeric identifier obtained from
            ``get_security_id_by_ticker_tool``.

    Returns:
        A chronologically-sorted list of ISO date strings (format
        "YYYY-MM-DD"), e.g. ["2008-12-31", "2009-12-31", …].
    """
    return list_year_end_dates_for_security(security_id)


@_make_tool
def get_year_end_value_tool(security_id: int, year: int) -> float:
    """Fetch the TSR index value for *security_id* at 31-Dec-*year*.

    Args:
        security_id: Numeric identifier of the security whose value is
            requested.
        year: Four-digit calendar year (e.g. 2013).

    Returns:
        Dollar value of a $100 investment on the specified year-end date.
    """
    return get_year_end_value(security_id, year)


@_make_tool
def compute_percent_change_tool(start_value: float, end_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        start_value: Initial value.
        end_value: Final value.

    Returns:
        Percentage change expressed on a 0-to-100 scale, i.e. ``(end-start) /\n        start * 100``.
    """
    return compute_percent_change(start_value, end_value)

# ---------------------------------------------------------------------------
#  Noise / exploration tools (not required for the optimal solution)         #
# ---------------------------------------------------------------------------


@_make_tool
def list_all_tickers_tool() -> List[str]:
    """Return every ticker symbol present in the database.

    Returns:
        Alphabetically-sorted ticker symbols.
    """
    return list_all_tickers()


@_make_tool
def get_sector_of_security_tool(ticker: str) -> str:
    """Return the industry sector associated with a ticker.

    Args:
        ticker: Security ticker symbol (case-insensitive).

    Returns:
        Sector label stored in the database (e.g. "Media").
    """
    return get_sector_of_security(ticker)


@_make_tool
def list_indices_tool() -> List[str]:
    """List all stock-index names defined in the database.

    Returns:
        Index names such as "S&P 500" or "MEDIA INDEX".
    """
    return list_indices()


@_make_tool
def list_constituents_of_index_tool(index_name: str) -> List[str]:
    """Return ticker symbols that belong to a specified stock index.

    Args:
        index_name: Exact index name as stored in the database (case-sensitive).

    Returns:
        Ticker symbols for all constituents of the index.
    """
    return list_constituents_of_index(index_name)


@_make_tool
def list_corporate_actions_tool(
    ticker: str, start_year: int = 2000, end_year: int = 2100
) -> List[Tuple[str, str]]:
    """List corporate actions for *ticker* within a year window.

    Args:
        ticker: Security ticker symbol.
        start_year: Inclusive first year of the window (default 2000).
        end_year: Inclusive last year of the window (default 2100).

    Returns:
        A list of `(action_date, action_type)` tuples sorted chronologically.
    """
    return list_corporate_actions(ticker, start_year, end_year)

###############################################################################
# Helper to assemble the ToolCallingAgent                                     #
###############################################################################

def _build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to every declared tool.

    Args:
        model_name: Chat-model identifier understood by *OpenAIModel*.
        api_key: OpenAI-compatible API key (``None`` to read from env).
        api_base: Alternative base URL for non-OpenAI endpoints.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for ``run()``.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    all_tools = [
        # Essentials
        get_security_id_by_ticker_tool,
        list_year_end_dates_for_security_tool,
        get_year_end_value_tool,
        compute_percent_change_tool,
        # Noise
        list_all_tickers_tool,
        get_sector_of_security_tool,
        list_indices_tool,
        list_constituents_of_index_tool,
        list_corporate_actions_tool,
    ]

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=10,
        return_full_result=True,  # capture intermediate steps for debugging
        verbosity_level=0,        # mute stdout for automated grading
    )

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple command-line interface
    """Run the agent with the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial reasoning agent (smolagents edition).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's concise answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Write the concise answer
    Path(args.output).write_text(run_result.output.strip())

    # 4️⃣  Persist verbose trace for debugging / grading
    verbose: Dict[str, Any] = {
        "output": run_result.output,
    }

    if hasattr(run_result, "messages"):
        try:
            verbose["messages"] = [
                m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages
            ]
        except Exception:  # pragma: no cover – safeguard
            verbose["messages"] = str(run_result.messages)

    if hasattr(run_result, "steps"):
        try:
            verbose["steps"] = run_result.steps
        except Exception:
            verbose["steps"] = str(run_result.steps)

    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()