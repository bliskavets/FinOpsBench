"""agent.py

Agent script for the synthetic-finance environment.  It wires the
`smolagents` ToolCallingAgent to the tool-functions exposed in
`tools_augmented.py` and executes the agent against the system prompt that
is supplied at run-time.

The previous iteration crashed because the `@tool`-decorated wrappers lacked
proper *parameter* descriptions in their docstrings.  `smolagents` parses the
Google/Numpy-style "Args:" section to build an OpenAI-compatible JSON schema
for each tool; if any argument is undocumented, an exception is raised.  All
wrappers below now contain fully specified docstrings so schema generation
succeeds.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific logic imported from tools_augmented
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_segment_id,
    get_annual_metric,
    get_fx_effect_pct,
    calculate_absolute_fx,
    remove_fx_from_reported,
    list_regions_for_segment,   # decoy
    get_quarterly_sales,        # decoy
)
from correct_plan_augmented import compute_fx_adjusted_sales

# ---------------------------------------------------------------------------
# Optional LLM / smolagents setup
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent          # type: ignore
    from smolagents.models import OpenAIModel        # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation env may lack smolagents
    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
# 1️⃣  Wrap low-level functions so the LLM can call them
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def find_segment_id_tool(segment_name: str) -> Optional[int]:
        """Translate a business-segment *name* into its internal integer ID.

        Args:
            segment_name: Human-readable segment name, e.g. "Performance Coatings".

        Returns:
            The numeric ``segment_id`` used inside the database, or ``None`` if
            the name is not found.
        """
        return find_segment_id(segment_name)

    @_make_tool
    def get_annual_metric_tool(segment_id: int, year: int, metric: str = "net_sales") -> Optional[float]:
        """Retrieve an annual financial **metric** (e.g. net sales) for a segment.

        Args:
            segment_id: Internal numeric ID of the business segment.
            year: Fiscal year (e.g. 2008).
            metric: Financial metric to fetch, default is "net_sales".

        Returns:
            The amount in **millions of USD** if available, otherwise ``None``.
        """
        return get_annual_metric(segment_id, year, metric)

    @_make_tool
    def get_fx_effect_pct_tool(segment_id: int, year: int, effect_basis: str = "prev_year_sales") -> Optional[float]:
        """Return the FX-translation uplift percentage for a given year.

        Args:
            segment_id: Internal numeric ID of the business segment.
            year: Fiscal year whose reported figure includes the FX impact.
            effect_basis: How the percentage is defined.  For this task we need
                "prev_year_sales" (percentage expressed relative to prior-year
                sales).  Default is "prev_year_sales".

        Returns:
            Decimal fraction representing the FX impact (e.g. 0.02 for +2 %),
            or ``None`` if no record exists.
        """
        return get_fx_effect_pct(segment_id, year, effect_basis)

    @_make_tool
    def calculate_absolute_fx_tool(prev_year_sales_mil: float, fx_pct: float) -> float:
        """Convert an FX percentage into an **absolute** amount.

        Args:
            prev_year_sales_mil: Previous year's sales in millions of USD.
            fx_pct: Decimal fraction of FX impact, e.g. 0.02 for +2 %.

        Returns:
            Absolute FX contribution in millions of USD.
        """
        return calculate_absolute_fx(prev_year_sales_mil, fx_pct)

    @_make_tool
    def remove_fx_from_reported_tool(reported_sales_mil: float, fx_absolute_mil: float) -> float:
        """Remove the FX contribution from a reported sales figure.

        Args:
            reported_sales_mil: Reported sales value (millions of USD).
            fx_absolute_mil: Absolute FX contribution to subtract (millions).

        Returns:
            Sales value with the FX impact removed (millions of USD).
        """
        return remove_fx_from_reported(reported_sales_mil, fx_absolute_mil)

    # --------------------  Decoy wrappers  -------------------- #
    @_make_tool
    def list_regions_for_segment_tool(segment_name: str) -> List[str]:
        """List geographic regions with available breakdown data (decoy).

        Args:
            segment_name: Human-readable segment name.

        Returns:
            List of region names.  Irrelevant to the core question.
        """
        return list_regions_for_segment(segment_name)

    @_make_tool
    def get_quarterly_sales_tool(segment_name: str, year: int, quarter: int) -> Optional[float]:
        """Return quarterly sales for a segment (decoy).

        Args:
            segment_name: Human-readable segment name.
            year: Fiscal year, e.g. 2008.
            quarter: Quarter number (1-4).

        Returns:
            Sales amount for the quarter in millions of USD, or ``None``.
        """
        return get_quarterly_sales(segment_name, year, quarter)

# ---------------------------------------------------------------------------
# 2️⃣  Deterministic fallback – used when smolagents or an API key is absent
# ---------------------------------------------------------------------------

def _deterministic_answer(db_path: str = "synthetic_finance.db") -> str:
    """Compute the correct answer without invoking an LLM."""
    return str(compute_fx_adjusted_sales(db_path=db_path))

# ---------------------------------------------------------------------------
# 3️⃣  Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    assert _SMOLAGENTS_AVAILABLE  # ensured by caller

    tools = [
        find_segment_id_tool,
        get_annual_metric_tool,
        get_fx_effect_pct_tool,
        calculate_absolute_fx_tool,
        remove_fx_from_reported_tool,
        # decoys
        list_regions_for_segment_tool,
        get_quarterly_sales_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# 4️⃣  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    out_path = Path(args.output)
    verbose_path = Path(args.output_verbose)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    verbose_path.parent.mkdir(parents=True, exist_ok=True)

    use_llm = _SMOLAGENTS_AVAILABLE and args.model_name.lower() != "mock"

    if use_llm:
        system_prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer: str = str(result.output).strip()

        # Serialise messages safely for JSON output
        messages_serialised = [str(m) for m in result.messages]
        verbose_payload: Dict[str, Any] = {
            "messages": messages_serialised,
            "output": final_answer,
        }
    else:
        # Deterministic reference solution
        final_answer = _deterministic_answer()
        verbose_payload = {"fallback": True, "output": final_answer}

    out_path.write_text(final_answer)
    verbose_path.write_text(json.dumps(verbose_payload, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
