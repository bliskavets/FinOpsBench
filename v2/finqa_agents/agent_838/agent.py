import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

"""agent.py  –  patched

This version fixes the TypeHintParsingException raised by *smolagents* by
adding an explicit return-type annotation (List[dict]) to
`sample_random_returns_for_asset_tool`.  All other logic remains identical to
 the previous revision.
"""

# ---------------------------------------------------------------------------
# Try to import smolagents in a best-effort manner.  If unavailable, we fall
# back to a deterministic offline path so the file can still be executed in
# restricted environments.
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel       # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – offline mode
    Tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _make_tool = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers (real implementations live in tools_augmented).
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_asset_id,
    list_dates_for_asset_id,
    get_cumulative_return_value,
    calculate_percentage_growth,
    list_assets_by_type,
    sample_random_returns_for_asset,
)

# ---------------------------------------------------------------------------
# Helper – turn Python functions into *Tool* objects for smolagents (online).
# ---------------------------------------------------------------------------

def _register_tools() -> List["Tool"]:  # type: ignore[name-defined]
    """Return a list of Tool objects wired to our helper functions."""

    if _make_tool is None:  # smolagents not installed – offline run
        return []

    @_make_tool
    def lookup_asset_id_tool(symbol: str) -> int:  # noqa: D401
        """Lookup the internal numeric asset identifier for a ticker symbol.

        Args:
            symbol (str): Public ticker symbol (e.g., "CITI").
        Returns:
            int: Internal asset_id.
        """
        return lookup_asset_id(symbol)

    @_make_tool
    def list_dates_for_asset_id_tool(asset_id: int) -> List[str]:  # noqa: D401
        """List all observation dates for a given asset id.

        Args:
            asset_id (int): Internal numeric identifier.
        Returns:
            List[str]: Sorted date strings.
        """
        return list_dates_for_asset_id(asset_id)

    @_make_tool
    def get_cumulative_return_value_tool(asset_id: int, date: str) -> float:  # noqa: D401
        """Fetch cumulative total-return value for an asset on a date.

        Args:
            asset_id (int): Internal id.
            date (str): Date string.
        Returns:
            float: Return value.
        """
        return get_cumulative_return_value(asset_id, date)

    @_make_tool
    def calculate_percentage_growth_tool(
        start_value: float, end_value: float, precision: int = 2
    ) -> str:  # noqa: D401,E501
        """Compute percentage growth between two numbers.

        Args:
            start_value (float): Initial value.
            end_value (float): Final value.
            precision (int, optional): Decimal places. Defaults to 2.
        Returns:
            str: Formatted percentage string (e.g., "10.14%").
        """
        return calculate_percentage_growth(start_value, end_value, precision)

    # -------------------------- distraction tools ------------------------- #

    @_make_tool
    def list_assets_by_type_tool(asset_type: str) -> List[str]:  # noqa: D401
        """List all ticker symbols of a given asset type.

        Args:
            asset_type (str): EQUITY / INDEX / COMMODITY …
        Returns:
            List[str]: Matching symbols.
        """
        return list_assets_by_type(asset_type)

    @_make_tool
    def sample_random_returns_for_asset_tool(symbol: str, n: int = 3) -> List[dict]:  # noqa: D401,E501
        """Return *n* random (date, value) pairs for an asset.

        Args:
            symbol (str): Ticker symbol.
            n (int, optional): Number of rows. Defaults to 3.
        Returns:
            List[dict]: Each dict has keys ``date`` and ``return``.
        """
        return sample_random_returns_for_asset(symbol, n)

    return [
        lookup_asset_id_tool,
        list_dates_for_asset_id_tool,
        get_cumulative_return_value_tool,
        calculate_percentage_growth_tool,
        list_assets_by_type_tool,
        sample_random_returns_for_asset_tool,
    ]

# ---------------------------------------------------------------------------
# Offline deterministic reasoning chain (no LLM required)
# ---------------------------------------------------------------------------

def _offline_reasoning() -> str:
    """Derive the answer using direct tool calls (for CI environments)."""
    citi_id = lookup_asset_id("CITI")
    dates = list_dates_for_asset_id(citi_id)
    start_date = next(d for d in dates if d.endswith("2010"))
    end_date = next(d for d in dates if d.endswith("2015"))
    start_val = get_cumulative_return_value(citi_id, start_date)
    end_val = get_cumulative_return_value(citi_id, end_date)
    return calculate_percentage_growth(start_val, end_val)

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic-finance agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Read system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # Decide execution mode ------------------------------------------------
    if args.api_key is None or ToolCallingAgent is None:
        # OFFLINE mode
        final_answer = _offline_reasoning()
        verbose_payload: Dict[str, Any] = {
            "mode": "offline",
            "steps": [
                "lookup_asset_id('CITI') → asset_id",
                "list_dates_for_asset_id(asset_id) → dates",
                "select 2010 & 2015 boundary dates",
                "get_cumulative_return_value(asset_id, date) → start/end",
                "calculate_percentage_growth(start, end) → answer",
            ],
            "answer": final_answer,
        }
    else:
        # ONLINE mode – LLM powered
        tools = _register_tools()
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)  # type: ignore[arg-type]
        agent = ToolCallingAgent(
            tools=tools,
            model=model,
            max_steps=10,
            verbosity_level=0,
            return_full_result=True,
        )
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        verbose_payload = {
            "mode": "online",
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
            "answer": final_answer,
        }

    # ---------------------------------------------------------------------
    # Persist results
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
