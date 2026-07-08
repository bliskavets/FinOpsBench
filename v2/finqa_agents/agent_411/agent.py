import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents -------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – expected in evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the AUGMENTED tool-set --------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_espp_program_names,
    get_program_id,
    list_years_with_data,
    get_shares_issued,
    get_weighted_avg_price,
    calculate_dollar_value,
    aggregate_values,
    # Distraction helpers --------------------------------------------------
    get_dividend_for_year,
    list_stock_splits,
)

###############################################################################
#                         smolagents tool wrappers                            #
###############################################################################

@_make_tool
def list_espp_program_names_tool() -> List[str]:
    """Return the names of every stock-purchase programme stored.

    Args:
        None
    Returns:
        A list of programme names (strings).
    """
    return list_espp_program_names()


@_make_tool
def get_program_id_tool(program_name: str) -> int:
    """Translate *program_name* into the database's internal identifier.

    Args:
        program_name: Exact programme name returned by
            ``list_espp_program_names_tool``.
    Returns:
        The integer ``program_id`` corresponding to *program_name*.
    """
    return get_program_id(program_name)


@_make_tool
def list_years_with_data_tool(
    program_id: int, start_year: int | None = None, end_year: int | None = None
) -> List[int]:
    """List fiscal years that contain *both* share and price data.

    Args:
        program_id: Internal identifier from ``get_program_id_tool``.
        start_year: Optional lower bound (inclusive).
        end_year: Optional upper bound (inclusive).
    Returns:
        List of fiscal years (ascending order).
    """
    return list_years_with_data(program_id, start_year, end_year)


@_make_tool
def get_shares_issued_tool(program_id: int, year: int) -> int:
    """Return the number of shares issued for *program_id* in *year*.

    Args:
        program_id: Programme identifier.
        year: Fiscal year (e.g., 2009).
    Returns:
        Share count as integer.
    """
    return get_shares_issued(program_id, year)


@_make_tool
def get_weighted_avg_price_tool(program_id: int, year: int) -> float:
    """Return the weighted-average issuance price for a given year.

    Args:
        program_id: Programme identifier.
        year: Fiscal year.
    Returns:
        Price in USD (float).
    """
    return get_weighted_avg_price(program_id, year)


@_make_tool
def calculate_dollar_value_tool(shares: int, price: float) -> float:
    """Compute *shares × price* rounded to two decimals.

    Args:
        shares: Number of shares.
        price: Weighted-average price per share.
    Returns:
        Monetary value in USD, rounded to 2 dp.
    """
    return calculate_dollar_value(shares, price)


@_make_tool
def aggregate_values_tool(values: List[float]) -> float:
    """Sum a list of monetary values, rounding the total to two decimals.

    Args:
        values: Individual monetary amounts.
    Returns:
        Aggregated total value, rounded to 2 dp.
    """
    return aggregate_values(values)

# ---------------------------------------------------------------------------
# Distraction tools (not required for the optimal reasoning path) -----------
# ---------------------------------------------------------------------------

@_make_tool
def get_dividend_for_year_tool(year: int) -> float:
    """Return the cash dividend per share declared in *year* (decoy).

    Args:
        year: Fiscal year.
    Returns:
        Dividend per share in USD.
    """
    return get_dividend_for_year(year)


@_make_tool
def list_stock_splits_tool() -> List[Dict[str, Any]]:
    """Return historical stock-split events (decoy).

    Args:
        None
    Returns:
        A list of dicts describing stock splits.
    """
    return list_stock_splits()

###############################################################################
#                               Agent builder                                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and configure a smolagents ``ToolCallingAgent``.

    Args:
        model_name: OpenAI chat-model ID (default: gpt-3.5-turbo-0613).
        api_key: OpenAI API key (falls back to env var ``OPENAI_API_KEY``).
        api_base: Optional custom API base URL.
    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tool_objs = [
        list_espp_program_names_tool,
        get_program_id_tool,
        list_years_with_data_tool,
        get_shares_issued_tool,
        get_weighted_avg_price_tool,
        calculate_dollar_value_tool,
        aggregate_values_tool,
        # Decoys ------------------------------------------------------------
        get_dividend_for_year_tool,
        list_stock_splits_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep stdout clean during automated evaluation
        return_full_result=True,
    )
    return agent

###############################################################################
#                          Utility: JSON serialisation                        #
###############################################################################

def _serialise_messages(messages: Any) -> Any:  # noqa: ANN401 – heterogeneous
    """Convert ``ChatMessage`` (or arbitrary) objects to JSON-serialisable forms."""
    serialised = []
    if messages is None:
        return serialised

    for msg in messages:
        # smolagents' ChatMessage inherits from pydantic.BaseModel → model_dump()
        if hasattr(msg, "model_dump"):
            serialised.append(msg.model_dump())  # type: ignore[attr-defined]
        else:
            serialised.append(str(msg))
    return serialised

###############################################################################
#                               CLI entry-point                               #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent and persist both the answer and its reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the ESPP valuation agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent -----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    rich_result = agent.run(system_prompt)  # returns a RichResult object
    final_answer = rich_result.output if hasattr(rich_result, "output") else str(rich_result)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(str(final_answer).strip())

    verbose_blob: Dict[str, Any] = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(rich_result, "messages", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2))


if __name__ == "__main__":
    main()
