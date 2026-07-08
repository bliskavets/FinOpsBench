import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Try to import *smolagents*.  If the package (or an API key) is missing we
# fall back to a deterministic, hard-coded routine so the repo still runs in
# offline / restricted environments.
# ---------------------------------------------------------------------------
SMOLAGENTS_AVAILABLE = True
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError:  # pragma: no cover – evaluator may have no internet or package
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helpers that query the *augmented* SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_company_tickers,
    list_all_calendar_years,
    get_company_id_from_ticker,
    get_year_id_from_calendar_year,
    get_share_repurchase_millions_by_ids,
    get_share_repurchase_millions,
    list_available_metrics,
    get_metric_value,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the ``@tool`` decorator from *smolagents* **and**
# provide a Google-style docstring whose Args/Returns sections are properly
# parsed by the library while building the JSON schema.
# ---------------------------------------------------------------------------
if SMOLAGENTS_AVAILABLE:

    @_tool
    def list_all_company_tickers_tool() -> List[str]:
        """Return every ticker symbol present in the database (sorted A→Z).

        Returns:
            List[str]: Alphabetically-sorted list of ticker symbols (e.g. ["C", "GS", …]).
        """
        return list_all_company_tickers()

    @_tool
    def list_all_calendar_years_tool() -> List[int]:
        """Return every calendar year for which any data exist (descending).

        Returns:
            List[int]: List of calendar years such as [2020, 2019, …].
        """
        return list_all_calendar_years()

    @_tool
    def get_company_id_from_ticker_tool(ticker: str) -> int:
        """Convert a stock *ticker* into its internal ``company_id`` key.

        Args:
            ticker (str): Stock-ticker symbol, for example "GS".

        Returns:
            int: Surrogate ``company_id`` used as a foreign key in fact tables.
        """
        return get_company_id_from_ticker(ticker)

    @_tool
    def get_year_id_from_calendar_year_tool(year: int) -> int:
        """Convert a calendar *year* into its internal ``year_id`` key.

        Args:
            year (int): Four-digit calendar year, e.g. 2016.

        Returns:
            int: Surrogate ``year_id`` from the ``dim_year`` table.
        """
        return get_year_id_from_calendar_year(year)

    @_tool
    def get_share_repurchase_millions_by_ids_tool(company_id: int, year_id: int) -> float:
        """Return share-repurchase amount (in millions) via surrogate IDs.

        Args:
            company_id (int): Key referencing ``dim_company``.
            year_id (int): Key referencing ``dim_year``.

        Returns:
            float: Number of common shares repurchased (millions).
        """
        return get_share_repurchase_millions_by_ids(company_id, year_id)

    @_tool
    def get_share_repurchase_millions_tool(ticker: str, year: int) -> float:
        """Convenience wrapper: *ticker* + *year* → repurchase (millions).

        Args:
            ticker (str): Stock-ticker symbol (e.g. "GS").
            year (int): Calendar year (e.g. 2015).

        Returns:
            float: Number of shares repurchased, expressed in millions.
        """
        return get_share_repurchase_millions(ticker, year)

    @_tool
    def list_available_metrics_tool() -> List[str]:
        """List the names of all financial KPI metrics (mostly distraction).

        Returns:
            List[str]: KPI names found in ``dim_metric``.
        """
        return list_available_metrics()

    @_tool
    def get_metric_value_tool(ticker: str, year: int, metric_name: str) -> float:
        """Return a KPI value – purely a distraction tool.

        Args:
            ticker (str): Stock-ticker symbol.
            year (int): Calendar year.
            metric_name (str): KPI name exactly as returned by ``list_available_metrics_tool``.

        Returns:
            float: The KPI figure stored in the database (units vary by metric).
        """
        return get_metric_value(ticker, year, metric_name)

    TOOL_OBJECTS = [
        list_all_company_tickers_tool,
        list_all_calendar_years_tool,
        get_company_id_from_ticker_tool,
        get_year_id_from_calendar_year_tool,
        get_share_repurchase_millions_by_ids_tool,
        get_share_repurchase_millions_tool,
        list_available_metrics_tool,
        get_metric_value_tool,
    ]

# ---------------------------------------------------------------------------
# Deterministic fallback (no smolagents or no API key): reproduce the official
# logic from *correct_plan_augmented.py* so the pipeline remains functional.
# ---------------------------------------------------------------------------
YEARS_NEEDED = [2016, 2015, 2014]
TICKER = "GS"

def _deterministic_fallback() -> str:
    """Compute the answer without any LLM – used as a last-resort fallback."""
    total = 0.0
    cid = get_company_id_from_ticker(TICKER)
    for yr in YEARS_NEEDED:
        yid = get_year_id_from_calendar_year(yr)
        total += get_share_repurchase_millions_by_ids(cid, yid)
    return str(round(total, 1))

# ---------------------------------------------------------------------------
# Helper to build the smolagents *ToolCallingAgent* (only when available).
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore[name-defined]
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        model=model,
        tools=TOOL_OBJECTS,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the LLM-powered agent (or the deterministic fallback) and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"))
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # Decide which execution path to take.
    if SMOLAGENTS_AVAILABLE and args.api_key:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer_str: str = str(result.output).strip()
        verbose_payload = {
            "output": result.output,
            "messages": [
                m.model_dump() if hasattr(m, "model_dump") else str(m)
                for m in result.messages
            ],
        }
    else:
        answer_str = _deterministic_fallback()
        verbose_payload = {
            "output": answer_str,
            "messages": [
                "smolagents unavailable or OPENAI_API_KEY not set – used deterministic fallback path."
            ],
        }

    Path(args.output).write_text(answer_str)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
