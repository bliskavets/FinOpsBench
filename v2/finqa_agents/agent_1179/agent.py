import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_symbol_for_series,
    get_symbol_for_index,
    get_security_id,
    get_closing_price,
    list_prices_between,
    calculate_simple_return,
    get_dividend,
    list_all_securities_by_type,
)

###############################################################################
# smolagents tool wrappers – every function MUST carry type-hints, *including* the
# return type, otherwise the framework raises an exception (the bug we fix here).
###############################################################################


@_tool
def get_symbol_for_series_tool(series_name: str) -> Optional[str]:
    """Translate a share-class descriptor such as "series c" into its ticker.

    Args:
        series_name: Human-readable share-class description (e.g. "series c").

    Returns:
        Corresponding ticker symbol (e.g. "DISCK") or *None* if unknown.
    """
    return get_symbol_for_series(series_name)


@_tool
def get_symbol_for_index_tool(index_name: str) -> Optional[str]:
    """Translate an equity-index name such as "S&P 500" into its internal symbol.

    Args:
        index_name: Human-readable index name.

    Returns:
        Internal ticker symbol (e.g. "SP500") or *None* if not found.
    """
    return get_symbol_for_index(index_name)


@_tool
def get_security_id_tool(symbol: str) -> Optional[int]:
    """Convert a ticker *symbol* into the primary-key *security_id*.

    Args:
        symbol: Ticker symbol (e.g. "DISCK").

    Returns:
        The security_id integer or *None* if the symbol does not exist.
    """
    return get_security_id(symbol)


@_tool
def get_closing_price_tool(security_id: int, trade_date: str) -> Optional[float]:
    """Retrieve the closing price for *security_id* on *trade_date*.

    Args:
        security_id: Primary-key identifier from *securities* table.
        trade_date:   Trade date in ISO format YYYY-MM-DD.

    Returns:
        Closing price or *None* if missing.
    """
    return get_closing_price(security_id, trade_date)


@_tool
def list_prices_between_tool(security_id: int, start_date: str, end_date: str) -> List[Tuple[str, float]]:  # noqa: E501
    """Return all (date, price) tuples between *start_date* and *end_date*.

    Args:
        security_id: Primary-key identifier.
        start_date:  Inclusive start date (YYYY-MM-DD).
        end_date:    Inclusive end date (YYYY-MM-DD).

    Returns:
        A list of (date, close_price) tuples ordered by date ascending.
    """
    return list_prices_between(security_id, start_date, end_date)


@_tool
def calculate_simple_return_tool(security_id: int, start_date: str, end_date: str) -> Optional[float]:
    """Calculate simple % return between two dates for *security_id*.

    Args:
        security_id: Primary-key identifier.
        start_date:  Inclusive start date (YYYY-MM-DD).
        end_date:    Inclusive end date (YYYY-MM-DD).

    Returns:
        Simple return as decimal fraction or *None* if any price is missing.
    """
    return calculate_simple_return(security_id, start_date, end_date)


@_tool
def get_dividend_tool(security_id: int, ex_date: str) -> Optional[float]:
    """Return cash dividend (USD) for *security_id* on the given *ex_date*.

    Args:
        security_id: Primary-key identifier.
        ex_date:     Ex-dividend date (YYYY-MM-DD).

    Returns:
        Dividend amount or *None* if none declared.
    """
    return get_dividend(security_id, ex_date)


@_tool
def list_all_securities_by_type_tool(sec_type: str) -> List[str]:
    """List all ticker symbols whose *type* matches ``sec_type``.

    Args:
        sec_type: Security type (e.g. "STOCK", "INDEX").

    Returns:
        Sorted list of symbols.
    """
    return list_all_securities_by_type(sec_type)


###############################################################################
# Helper to build the agent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all wrapper tools."""

    tools = [
        get_symbol_for_series_tool,
        get_symbol_for_index_tool,
        get_security_id_tool,
        get_closing_price_tool,
        list_prices_between_tool,
        calculate_simple_return_tool,
        get_dividend_tool,
        list_all_securities_by_type_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True)


###############################################################################
# JSON-serialisation helper
###############################################################################

def _serialise_message(msg: Any):  # noqa: ANN401
    """Convert agent messages into JSON-serialisable Python objects."""
    if hasattr(msg, "model_dump"):
        return msg.model_dump(exclude_none=True)
    if hasattr(msg, "dict"):
        return msg.dict()
    if isinstance(msg, (str, int, float, bool)) or msg is None:
        return msg
    return str(msg)


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-calling financial reasoning agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-call trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = _build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose trace
    serialised_messages: List[Any] = [_serialise_message(m) for m in agent_result.messages]
    verbose_payload = {"output": final_answer, "messages": serialised_messages}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
