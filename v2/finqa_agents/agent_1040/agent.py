import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional, Union

# ---------------------------------------------------------------------------
# Optional smolagents import – we fall back to an "offline" deterministic
# mode when the library is unavailable (for CI environments with no internet)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool  # type: ignore

    _SMOL_AVAILABLE = True
except ImportError:  # pragma: no cover
    _SMOL_AVAILABLE = False

# ---------------------------------------------------------------------------
# Import domain-specific helper functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_fund_categories,
    get_quarterly_fair_values,
    compute_sum,
    compute_difference,
    absolute_value,
    get_macro_indicator,
    get_fx_rate,
)

###############################################################################
# 1️⃣  Wrap helper functions as smolagents Tools (only when available)        #
###############################################################################
if _SMOL_AVAILABLE:

    @_tool
    def list_all_fund_categories_tool() -> List[str]:
        """Return every fund-category name stored in the finance database."""
        return list_all_fund_categories()

    @_tool
    def get_quarterly_fair_values_tool(category: str, year: int) -> List[float]:
        """Return the four quarterly fair-value figures (in millions).

        Args:
            category: Fund category name (e.g. "private_equity").
            year: Fiscal year of interest (e.g. 2012).

        Returns:
            A list containing **exactly four** floats corresponding to Q1–Q4
            fair-value amounts.
        """
        return get_quarterly_fair_values(category, year)

    @_tool
    def compute_sum_tool(values: List[Union[int, float]]) -> float:
        """Compute the arithmetic sum of the supplied *values* list.

        Args:
            values: List of numeric values (int or float).

        Returns:
            The numeric sum as a float.
        """
        return compute_sum(values)

    @_tool
    def compute_difference_tool(a: Union[int, float], b: Union[int, float]) -> float:
        """Return the simple difference *a − b*.

        Args:
            a: First numeric operand.
            b: Second numeric operand.

        Returns:
            Result of *a − b* as float (can be negative).
        """
        return compute_difference(a, b)

    @_tool
    def absolute_value_tool(x: Union[int, float]) -> float:
        """Return the absolute value of *x*.

        Args:
            x: Numeric input.

        Returns:
            Non-negative float equal to |x|.
        """
        return absolute_value(x)

    # -------------------------- Distractor tools ---------------------------

    @_tool
    def get_macro_indicator_tool(year: int, name: str) -> float:
        """Fetch a macro-economic indicator (distractor).

        Args:
            year: Calendar year.
            name: Indicator name (e.g. "GDP_GROWTH").

        Returns:
            Indicator value as float.
        """
        return get_macro_indicator(year, name)

    @_tool
    def get_fx_rate_tool(year: int, pair: str) -> float:
        """Return FX rate for the given currency pair (distractor).

        Args:
            year: Calendar year.
            pair: Currency pair ticker such as "EUR/USD".

        Returns:
            Average FX rate as float.
        """
        return get_fx_rate(year, pair)

###############################################################################
# 2️⃣  Helper – construct a ToolCallingAgent when LLM mode is requested      #
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    if not _SMOL_AVAILABLE:
        raise RuntimeError("smolagents package not installed – cannot run LLM agent.")

    tool_objects: List[Tool] = [
        list_all_fund_categories_tool,
        get_quarterly_fair_values_tool,
        compute_sum_tool,
        compute_difference_tool,
        absolute_value_tool,
        # distractions ↓
        get_macro_indicator_tool,
        get_fx_rate_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Offline deterministic fallback (no external LLM needed)               #
###############################################################################

def _run_offline_dummy() -> str:
    """Deterministic path that produces the expected answer without an LLM."""
    q_2012 = get_quarterly_fair_values("private_equity", 2012)
    q_2011 = get_quarterly_fair_values("private_equity", 2011)
    total_2012 = compute_sum(q_2012)
    total_2011 = compute_sum(q_2011)
    delta = compute_difference(total_2012, total_2011)
    return str(int(absolute_value(delta)))

###############################################################################
# 4️⃣  JSON-serialisation helper                                             #
###############################################################################

def _to_jsonable(obj: Any) -> Any:  # noqa: D401
    """Recursively convert *obj* into JSON-serialisable primitives."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    if hasattr(obj, "to_dict"):
        return _to_jsonable(obj.to_dict())
    return str(obj)

###############################################################################
# 5️⃣  Command-line interface                                                #
###############################################################################

def main() -> None:  # noqa: D401
    """Run either the offline dummy or the LLM-powered agent and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for verbose logs")
    parser.add_argument("--model_name", default="offline_dummy", help="LLM model ID – use 'offline_dummy' for no LLM")
    parser.add_argument("--api_key", default=None, help="API key if needed")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # The system prompt is still read so that the interface matches between modes.
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------
    # Decide execution path
    # ---------------------------------------------------------------
    if args.model_name == "offline_dummy" or not _SMOL_AVAILABLE:
        answer = _run_offline_dummy()
        verbose_payload = {
            "mode": "offline_dummy",
            "steps": [
                "get_quarterly_fair_values('private_equity', 2012)",
                "get_quarterly_fair_values('private_equity', 2011)",
                "compute_sum → annual totals",
                "compute_difference",
                "absolute_value",
            ],
            "answer": answer,
        }
    else:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = str(result.output).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": answer,
            "messages": _to_jsonable(result.messages),  # type: ignore[attr-defined]
        }

    # ---------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
