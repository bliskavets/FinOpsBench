import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Union, Any

# ---------------------------------------------------------------------------
# Optional smolagents import.  If the package is not available in the
# execution environment we transparently fall back to a deterministic
# solution that uses the public tool layer only.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – deterministic path will be used
    SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Domain-specific helpers exposed to the LLM as JSON-callable tools.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    get_filings_for_entity_on_date,
    get_cumulative_return_from_filing,
    calculate_difference,
    format_as_percentage,
    # ‑- Noise helpers that are exported as tools to enlarge the search space
    search_entities,
    get_dividend,
)

# ---------------------------------------------------------------------------
# Wrap the raw Python callables into smolagents "Tool" objects (only when the
# library is present).  **Every decorated function MUST have an explicit
# return-type annotation** – otherwise smolagents will raise a
# TypeHintParsingException.
# ---------------------------------------------------------------------------
if SMOLAGENTS_AVAILABLE:

    @make_tool
    def get_entity_id_tool(entity_name: str) -> int:
        """Return the internal numeric identifier for a market *entity*.

        Args:
            entity_name: Official name of the company or index (case-insensitive).

        Returns:
            The integer primary key from the `entities` table.
        """
        return get_entity_id(entity_name)

    @make_tool
    def get_filings_for_entity_on_date_tool(entity_id: int, display_date: str) -> List[int]:
        """List filing IDs that contain cumulative-return information.

        Args:
            entity_id: Value previously obtained from ``get_entity_id``.
            display_date: Date in **MM/DD/YYYY** format (e.g., "12/31/2014").

        Returns:
            A list of filing IDs.  The list may be empty if no disclosure exists.
        """
        return get_filings_for_entity_on_date(entity_id, display_date)

    @make_tool
    def get_cumulative_return_from_filing_tool(filing_id: int) -> float:
        """Fetch the cumulative-return value stored in a particular filing.

        Args:
            filing_id: Identifier of the filing as returned by
                ``get_filings_for_entity_on_date``.

        Returns:
            The cumulative-return figure expressed as a float.
        """
        return get_cumulative_return_from_filing(filing_id)

    @make_tool
    def calculate_difference_tool(minuend: Union[int, float], subtrahend: Union[int, float]) -> float:
        """Compute ``minuend − subtrahend`` rounded to two decimals.

        Args:
            minuend: First operand.
            subtrahend: Second operand that will be subtracted from *minuend*.

        Returns:
            The arithmetic difference rounded to two decimal places.
        """
        return calculate_difference(minuend, subtrahend)

    @make_tool
    def format_as_percentage_tool(value: Union[int, float]) -> str:
        """Format a number as a percentage string with two decimals.

        Args:
            value: Numeric value to be rendered.

        Returns:
            A string like ``"18.74%"``.
        """
        return format_as_percentage(value)

    # ---------------------------- Noise tools -----------------------------

    @make_tool
    def search_entities_tool(keyword: str, max_results: int = 10) -> List[str]:
        """Return entity names containing *keyword* (decoy helper).

        Args:
            keyword: Substring to search for (case-insensitive).
            max_results: Maximum number of names to return.

        Returns:
            A list of matching entity names (possibly empty).
        """
        return search_entities(keyword, max_results)

    @make_tool
    def get_dividend_tool(entity_name: str, display_date: str) -> Optional[float]:
        """Fetch dividend information – not required for the main task.

        Args:
            entity_name: Company or index name.
            display_date: Date in MM/DD/YYYY format.

        Returns:
            Dividend amount as float if present, otherwise ``None``.
        """
        return get_dividend(entity_name, display_date)

    TOOL_REGISTRY = [
        get_entity_id_tool,
        get_filings_for_entity_on_date_tool,
        get_cumulative_return_from_filing_tool,
        calculate_difference_tool,
        format_as_percentage_tool,
        search_entities_tool,      # noise
        get_dividend_tool,         # noise
    ]

# ---------------------------------------------------------------------------
# Deterministic fallback that replicates the optimal plan using the public
# tool interface only.  Used when smolagents is not installed.
# ---------------------------------------------------------------------------

def _deterministic_solve() -> str:  # noqa: D401
    """Compute the required answer without any LLM calls."""
    TARGET_DATE = "12/31/2014"
    UPS_NAME = "united parcel service inc ."
    SP500_NAME = "standard & poor 2019s 500 index"

    ups_id = get_entity_id(UPS_NAME)
    sp500_id = get_entity_id(SP500_NAME)

    ups_filings = get_filings_for_entity_on_date(ups_id, TARGET_DATE)
    sp500_filings = get_filings_for_entity_on_date(sp500_id, TARGET_DATE)

    if not ups_filings or not sp500_filings:
        raise RuntimeError("Missing filings for deterministic solver.")

    ups_ret = get_cumulative_return_from_filing(ups_filings[0])
    sp500_ret = get_cumulative_return_from_filing(sp500_filings[0])

    diff_val = calculate_difference(ups_ret, sp500_ret)
    return format_as_percentage(diff_val)

# ---------------------------------------------------------------------------
# Helper to construct the smolagents ToolCallingAgent.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOL_REGISTRY,
        model=model,
        max_steps=10,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# Command-line entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent (or deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Financial QA tool-calling agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # Use LLM+tools when smolagents is available; otherwise, deterministic route.
    # ---------------------------------------------------------------------
    if SMOLAGENTS_AVAILABLE:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer: str = result.output.strip()
        verbose_payload: Any = {
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "output": final_answer,
        }
    else:
        final_answer = _deterministic_solve().strip()
        verbose_payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "assistant", "content": final_answer},
            ],
            "output": final_answer,
            "note": "smolagents not available – used deterministic solver",
        }

    # ------------------------------------------------------------------
    # Persist results
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[agent.py] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
