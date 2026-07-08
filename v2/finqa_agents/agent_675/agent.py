import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the **augmented** synthetic DB exists so every tool works.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # type: ignore

DB_FILE = "synthetic_finance.db"

# (Re-)build – idempotent and guarantees the rich schema is present.
build_database(DB_FILE)

# ---------------------------------------------------------------------------
# 2️⃣  Import the domain-level helper functions that will be exposed as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_company_id_by_ticker,
    get_latest_dividend_id_before,
    get_dividend_per_share,
    get_latest_holder_count_before,
    multiply,
    get_latest_close_price,
    get_board_meeting_summaries,
)

# ---------------------------------------------------------------------------
# 3️⃣  Wrap every helper in a shim decorated with `@tool` so *smolagents*
#     can auto-generate the JSON schema from the docstring.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install via `pip install smolagents`."
    ) from exc


@tool
def find_company_id_by_ticker_tool(ticker: str) -> Optional[int]:
    """Return the internal ``company_id`` that corresponds to a stock ticker.

    Args:
        ticker: Public market symbol, e.g. ``"AAPL"``.

    Returns:
        The integer company identifier if the ticker exists, otherwise ``None``.
    """
    return find_company_id_by_ticker(ticker)


@tool
def get_latest_dividend_id_before_tool(company_id: int, date_iso: str) -> Optional[int]:
    """Return the ``dividends.id`` for the most recent announcement **on/≤** ``date_iso``.

    Args:
        company_id: The internal company id obtained from ``companies`` table.
        date_iso: Cut-off date in *YYYY-MM-DD* format.

    Returns:
        The integer dividend id, or ``None`` if no announcement exists before the date.
    """
    return get_latest_dividend_id_before(company_id, date_iso)


@tool
def get_dividend_per_share_tool(dividend_id: int) -> float:
    """Return the cash amount paid *per share* for a given dividend.

    Args:
        dividend_id: Primary key of a record in the ``dividends`` table.

    Returns:
        The per-share cash dividend in USD.
    """
    return get_dividend_per_share(dividend_id)


@tool
def get_latest_holder_count_before_tool(company_id: int, date_iso: str) -> Optional[int]:
    """Return the most recent ``holder_count`` disclosed **on/≤** ``date_iso``.

    Args:
        company_id: Internal identifier for the company.
        date_iso: Reference date in *YYYY-MM-DD* format.

    Returns:
        Number of holders, or ``None`` if no disclosure exists before the date.
    """
    return get_latest_holder_count_before(company_id, date_iso)


@tool
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers and round the product to two decimals.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        ``a × b`` rounded to two decimal places.
    """
    return multiply(a, b)


# ------------------------- Optional / distraction tools -------------------------
@tool
def get_latest_close_price_tool(company_id: int, date_iso: str) -> Optional[float]:
    """Return the stock's closing price for the latest trading day **on/≤** ``date_iso``.

    Args:
        company_id: Internal company identifier.
        date_iso: Target date in *YYYY-MM-DD* format.

    Returns:
        The closing price as a float, or ``None`` if unavailable.
    """
    return get_latest_close_price(company_id, date_iso)


@tool
def get_board_meeting_summaries_tool(company_id: int) -> List[dict]:
    """Fetch textual summaries of board meetings for the specified company.

    Args:
        company_id: Internal company identifier.

    Returns:
        A list of dictionaries; each dict contains ``meeting_date`` and ``summary`` keys.
    """
    return get_board_meeting_summaries(company_id)


# ---------------------------------------------------------------------------
# 4️⃣  Helper that constructs a fully-wired ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the smolagents ``ToolCallingAgent``.

    Args:
        model_name: ID of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    API key for the model provider (OpenAI key or compatible).
        api_base:   Alternative API base URL (needed for Azure / self-hosted).

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        find_company_id_by_ticker_tool,
        get_latest_dividend_id_before_tool,
        get_dividend_per_share_tool,
        get_latest_holder_count_before_tool,
        multiply_tool,
        get_latest_close_price_tool,       # distraction
        get_board_meeting_summaries_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,       # ample for a 3–4 hop chain
        verbosity_level=2,  # concise console output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# 5️⃣  CLI entry-point – this is what the evaluation harness will invoke.
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the dividend-calculation agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to write the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
