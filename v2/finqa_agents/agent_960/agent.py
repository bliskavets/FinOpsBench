import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers backed by *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    add_values,
    calculate_percentage,
    get_amount_for_bucket,
    get_amount_for_year,
    get_grand_total_maturities,
    list_years_after,
)

# ---------------------------------------------------------------------------
# Optional LLM layer (smolagents).  We fall back to a deterministic solution
# if the library is missing or no API key is supplied.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – evaluation container may omit smolagents
    _SMOLAGENTS_AVAILABLE = False

###############################################################################
# Deterministic implementation – always works (no network required)
###############################################################################

def _offline_compute_answer() -> str:
    """Compute the percentage of debt maturing after 2019 **without** any LLM.

    Returns
    -------
    str
        Whole-number percentage string (e.g. "69%").
    """

    total = get_grand_total_maturities()
    if total is None:
        raise RuntimeError("Grand-total maturities missing from DB.")

    # Gather all amounts that mature strictly after 2019 plus the special
    # open-ended "thereafter" bucket.
    future_years = list_years_after(2019)
    amounts: List[int] = [get_amount_for_year(yr) or 0 for yr in future_years]

    thereafter_amt = get_amount_for_bucket("thereafter")
    if thereafter_amt is not None:
        amounts.append(thereafter_amt)

    numerator = add_values(amounts)
    return calculate_percentage(numerator, total)

###############################################################################
# LLM-exposed tool wrappers (only defined when *smolagents* is importable)
###############################################################################

if _SMOLAGENTS_AVAILABLE:

    @_make_tool
    def get_grand_total_maturities_tool() -> int:
        """Return the grand-total scheduled debt maturities.

        This is the denominator used when computing the percentage of debt
        that matures after a given point in time.
        """
        return get_grand_total_maturities()

    @_make_tool
    def list_years_after_tool(year: int) -> List[int]:
        """List calendar years that have explicit maturity rows strictly > *year*.

        Args:
            year: Four-digit reference year. Years returned will be **after** this
                value.
        """
        return list_years_after(year)

    @_make_tool
    def get_amount_for_year_tool(year: int) -> Optional[int]:
        """Return the scheduled debt maturity amount for a single calendar year.

        Args:
            year: Four-digit calendar year whose amount is requested (e.g. 2018).
        """
        return get_amount_for_year(year)

    @_make_tool
    def get_amount_for_bucket_tool(label: str) -> Optional[int]:
        """Return the maturity amount for a non-numeric bucket such as "thereafter".

        Args:
            label: Bucket identifier (case-insensitive), e.g. "thereafter".
        """
        return get_amount_for_bucket(label)

    @_make_tool
    def add_values_tool(values: List[int]) -> int:
        """Sum a sequence of integers.

        Args:
            values: List of integers to add together.
        """
        return add_values(values)

    @_make_tool
    def calculate_percentage_tool(part: int, whole: int) -> str:
        """Convert a fraction into a whole-number percentage string.

        Args:
            part: Numerator of the fraction.
            whole: Denominator of the fraction.
        """
        return calculate_percentage(part, whole)

###############################################################################
# Helper to build a ToolCallingAgent (when LLM execution is requested)
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
    """Instantiate a *smolagents* ToolCallingAgent wired to our wrappers."""

    tool_list = [
        get_grand_total_maturities_tool,
        list_years_after_tool,
        get_amount_for_year_tool,
        get_amount_for_bucket_tool,
        add_values_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – script style function
    """Run the agent (offline or LLM mode) and save outputs."""

    parser = argparse.ArgumentParser(description="Debt-maturity QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to save the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to capture verbose reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – triggers LLM mode)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Decide whether to use the LLM or deterministic fallback
    # ------------------------------------------------------------------
    use_llm = _SMOLAGENTS_AVAILABLE and args.api_key not in (None, "")

    if use_llm:
        # 1️⃣  Read the system prompt
        system_prompt = Path(args.system_prompt_file).read_text()

        # 2️⃣  Build & run the agent
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        final_answer = result.output.strip()

        verbose_payload: Dict[str, Any] = {
            "mode": "llm",
            "messages": getattr(result, "messages", None),
            "tool_calls": getattr(result, "tool_calls", getattr(result, "calls", None)),
            "final_answer": final_answer,
        }
    else:
        # Deterministic path – no external API calls
        final_answer = _offline_compute_answer()
        verbose_payload = {
            "mode": "offline_fallback",
            "final_answer": final_answer,
        }

    # ------------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
