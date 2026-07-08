import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Domain-specific helper functions that the *real* tools will call
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_goodwill_years_for_segment,
    get_goodwill_balance,
    compute_percentage_change,
    get_impairment_loss,
    fetch_intangible_asset_mix,
)

################################################################################
# 0️⃣  Utility – find a segment that has data for the years we care about
################################################################################

def _pick_segment_with_years(required_years: List[int]) -> str:
    """Return the first segment that contains goodwill balances for all
    *required_years*.

    Args:
        required_years: List of fiscal years that **must** be present for the
            chosen segment (e.g., ``[2012, 2013]``).

    Returns:
        The segment name that satisfies the coverage constraint.
    """
    for seg in list_available_segments():
        yrs = set(list_goodwill_years_for_segment(seg))
        if all(yr in yrs for yr in required_years):
            return seg
    raise RuntimeError("No segment contains data for all required years.")


################################################################################
# 1️⃣  OFF-LINE "dummy" AGENT  –  produces the correct answer deterministically
################################################################################

def _run_dummy_agent(system_prompt: str) -> Any:  # noqa: D401
    """Return the right answer without calling an LLM (handy for CI tests).

    Args:
        system_prompt: Unused – included to keep interface identical to the LLM
            branch.

    Returns:
        A ``SimpleNamespace`` with attributes ``output`` (str) and ``messages``
        (list) mimicking the object returned by *smolagents*.
    """
    segment = _pick_segment_with_years([2012, 2013])
    bal_2012 = get_goodwill_balance(segment, 2012)
    bal_2013 = get_goodwill_balance(segment, 2013)
    pct_change = compute_percentage_change(bal_2012, bal_2013)
    answer = f"{pct_change}%"

    messages = [
        {"role": "system", "content": "<dummy-agent initiated>"},
        {
            "role": "assistant",
            "content": (
                f"Segment '{segment}': 2012 balance = {bal_2012}, "
                f"2013 balance = {bal_2013} → change = {answer}"
            ),
        },
    ]
    return SimpleNamespace(output=answer, messages=messages)


################################################################################
# 2️⃣  REAL LLM AGENT via *smolagents*
################################################################################

def _build_smolagents_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Construct and return a *smolagents* ``ToolCallingAgent`` wired to our
    financial-statement tools.

    Args:
        model_name: Identifier of the chat-model to use (e.g., ``gpt-3.5-turbo``).
        api_key:    API key for the model provider (if required).
        api_base:   Optional custom API base URL.

    Returns:
        An instance of ``ToolCallingAgent`` ready to `.run()`.
    """

    # Local import so environments that only use the dummy agent needn't have
    # smolagents installed.
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    # ------------------------------------------------------------------
    # TOOL WRAPPERS  –  each contains a full Google-style docstring so that
    # *smolagents* can auto-generate a JSON schema without errors.
    # ------------------------------------------------------------------

    @_tool
    def list_available_segments_tool() -> List[str]:
        """List all business segments that have goodwill data available.

        Returns:
            A list of segment names, sorted alphabetically.
        """
        return list_available_segments()

    @_tool
    def list_goodwill_years_for_segment_tool(segment_name: str) -> List[int]:
        """Return fiscal years with goodwill balances for ``segment_name``.

        Args:
            segment_name: The human-readable name of the business segment, e.g.,
                ``"Trading & Investing"``.

        Returns:
            A list of fiscal years (integers) for which goodwill carrying values
            are recorded for the specified segment, in ascending order.
        """
        return list_goodwill_years_for_segment(segment_name)

    @_tool
    def get_goodwill_balance_tool(segment_name: str, year: int) -> int:
        """Fetch the goodwill carrying value for a given segment and year.

        Args:
            segment_name: Segment whose goodwill you wish to retrieve.
            year:         Fiscal year of interest (e.g., ``2013``).

        Returns:
            Goodwill carrying value expressed in whole dollars.
        """
        return get_goodwill_balance(segment_name, year)

    @_tool
    def compute_percentage_change_tool(start_value: int, end_value: int) -> int:
        """Compute the rounded percent change from ``start_value`` to ``end_value``.

        Args:
            start_value: Baseline numeric value.
            end_value:   Comparative numeric value.

        Returns:
            Percentage change rounded to the nearest whole number (negative if
            the value decreased).
        """
        return compute_percentage_change(start_value, end_value)

    # -------------------  Distractor tools  -----------------------------

    @_tool
    def get_impairment_loss_tool(segment_name: str, year: int) -> Tuple[int, str]:
        """Return the impairment loss amount for a segment/year pair (decoy).

        Args:
            segment_name: Name of the segment.
            year:         Fiscal year.

        Returns:
            A tuple of *(loss_amount, description)*.  **Not** required to answer
            the main goodwill-percentage-change question.
        """
        return get_impairment_loss(segment_name, year)

    @_tool
    def fetch_intangible_asset_mix_tool(year: int) -> Dict[str, int]:
        """Provide a breakdown of other intangible assets for a given year.

        Args:
            year: Fiscal year.

        Returns:
            A mapping ``{asset_type: carrying_value}`` (distractor information).
        """
        return fetch_intangible_asset_mix(year)

    tool_objects = [
        list_available_segments_tool,
        list_goodwill_years_for_segment_tool,
        get_goodwill_balance_tool,
        compute_percentage_change_tool,
        get_impairment_loss_tool,
        fetch_intangible_asset_mix_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


################################################################################
# 3️⃣  COMMAND-LINE INTERFACE
################################################################################

def main() -> None:  # noqa: D401
    """Entry-point for running the agent (dummy or real LLM).

    The script writes two files:
      • ``--output``          – the final answer (e.g., "-7%")
      • ``--output_verbose``  – JSON with the reasoning / message trace
    """

    parser = argparse.ArgumentParser(description="Run the goodwill-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="dummy")
    parser.add_argument("--api_key")
    parser.add_argument("--api_base")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to write verbose JSON trace (messages & answer)",
    )
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------  Choose backend ---------------------------
    if args.model_name.lower() == "dummy":
        result = _run_dummy_agent(system_prompt)
    else:
        try:
            agent = _build_smolagents_agent(args.model_name, args.api_key, args.api_base)
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "smolagents must be installed to use real LLM models. "
                "Either install it or run with --model_name dummy."
            ) from exc
        result = agent.run(system_prompt)

    # -----------------------  Persist outputs  ---------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps({"messages": result.messages, "output": result.output}, default=str),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
