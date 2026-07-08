import argparse
import json
import os
from pathlib import Path
from typing import Optional, Any, List

# ---------------------------------------------------------------------------
# Try to import *smolagents* – provide tiny stubs when the package is absent
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent                               # type: ignore
    from smolagents.models import OpenAIModel                             # type: ignore
    from smolagents.tools import tool as _make_tool                       # type: ignore
except ImportError:  # pragma: no cover – evaluation environment provides it

    def _make_tool(fn):  # type: ignore
        return fn

    class ToolCallingAgent:                                               # type: ignore
        """Ultra-minimal stub that executes nothing (offline test mode)."""

        def __init__(self, *_, **__):
            pass

        class _DummyRes:                                                  # type: ignore
            output: str = ""
            messages: List[str] = []

        def run(self, *_a, **_kw):  # noqa: D401
            return ToolCallingAgent._DummyRes()  # type: ignore

    class OpenAIModel:                                                    # type: ignore
        def __init__(self, *_, **__):
            pass

# ---------------------------------------------------------------------------
# Import *domain* logic from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    convert_readable_date_to_iso,
    resolve_ticker_to_instrument_id,
    get_calendar_date_id,
    get_closing_price,
    get_holders_of_record,
    compute_market_cap,
)

# ---------------------------------------------------------------------------
# Wrap domain functions so that smolagents can expose them to the LLM
# ---------------------------------------------------------------------------


@_make_tool
def convert_readable_date_to_iso_tool(date_text: str) -> str:
    """Convert a long-form date string (e.g. ‘March 28, 2005’) to ISO format.

    Args:
        date_text (str): Date in human-readable form.
    Returns:
        str: ISO date (YYYY-MM-DD).
    """

    return convert_readable_date_to_iso(date_text)


@_make_tool
def resolve_ticker_to_instrument_id_tool(ticker: str) -> int:
    """Resolve a stock ticker to its internal *instrument_id*.

    Args:
        ticker (str): Stock symbol such as "CMKTX".
    Returns:
        int: Internal identifier.
    """

    return resolve_ticker_to_instrument_id(ticker)


@_make_tool
def get_calendar_date_id_tool(iso_date: str) -> int:
    """Translate an ISO date into the database’s calendar `date_id`.

    Args:
        iso_date (str): Date in ISO format.
    Returns:
        int: Primary key in `calendar_dates` table.
    """

    return get_calendar_date_id(iso_date)


@_make_tool
def get_closing_price_tool(instrument_id: int, date_id: int) -> float:
    """Fetch the official closing price for an instrument and date.

    Args:
        instrument_id (int): ID from `resolve_ticker_to_instrument_id_tool`.
        date_id (int): ID from `get_calendar_date_id_tool`.
    Returns:
        float: Closing price in USD.
    """

    return get_closing_price(instrument_id, date_id)


@_make_tool
def get_holders_of_record_tool(instrument_id: int, date_id: int) -> int:
    """Return the number of holders of record for the instrument on the date.

    Args:
        instrument_id (int): as above.
        date_id (int): as above.
    Returns:
        int: Holder count.
    """

    return get_holders_of_record(instrument_id, date_id)


@_make_tool
def compute_market_cap_tool(closing_price: float, holders_of_record: int) -> float:
    """Compute market cap = price × holders_of_record (rounded 2 dp).

    Args:
        closing_price (float): Share price in USD.
        holders_of_record (int): Count of holders.
    Returns:
        float: Market capitalisation (USD).
    """

    return compute_market_cap(closing_price, holders_of_record)


TOOLS = [
    convert_readable_date_to_iso_tool,
    resolve_ticker_to_instrument_id_tool,
    get_calendar_date_id_tool,
    get_closing_price_tool,
    get_holders_of_record_tool,
    compute_market_cap_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent (online when API key provided, otherwise
# deterministic offline chain for CI)
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate a ToolCallingAgent wired to our TOOLS list."""

    # Offline deterministic stub ---------------------------------------------------
    if api_key is None:

        class _OfflineModel:  # pylint: disable=too-few-public-methods
            """Minimal model that always triggers the optimal first tool call."""

            def generate_response(self, *_a, **_kw):  # noqa: D401
                return {
                    "content": None,
                    "tool": "convert_readable_date_to_iso_tool",
                    "tool_input": {"date_text": "March 28, 2005"},
                }

        model = _OfflineModel()  # type: ignore
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,  # type: ignore
        max_steps=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point – run agent and dump answer & verbose trace
# ---------------------------------------------------------------------------

def _make_messages_serialisable(msgs: List[Any]) -> List[Any]:
    """Convert smolagents ChatMessage objects into JSON-serialisable form."""

    serialised = []
    for m in msgs:
        # Prefer *to_dict()* if the object exposes it, else fallback to str()
        if hasattr(m, "to_dict"):
            try:
                serialised.append(m.to_dict())  # type: ignore
                continue
            except Exception:  # noqa: BLE001
                pass
        # Final fallback – plain string representation
        serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the synthetic finance agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write detailed JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (omit for offline mode)")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI API base URL")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # ---------------------------------------------------------------------
    # Run the agent
    # ---------------------------------------------------------------------
    res = agent.run(system_prompt)
    answer_str: str = res.output.strip()

    # ---------------------------------------------------------------------
    # Persist concise answer
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer_str, encoding="utf-8")

    # ---------------------------------------------------------------------
    # Persist verbose trace – make sure it's JSON serialisable
    # ---------------------------------------------------------------------
    messages_serialisable = _make_messages_serialisable(getattr(res, "messages", []))
    verbose_payload = {"answer": answer_str, "messages": messages_serialisable}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
