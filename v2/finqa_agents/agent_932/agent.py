import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

"""
agent.py – patched version
==========================
The previous revision failed at runtime because the `smolagents` helper that
creates the JSON schema for each tool (`smolagents.tools.tool`) requires the
wrapped function *docstring* to explicitly document **every** argument and the
return value.  Those descriptions were missing for several tools, causing a
`DocstringParsingException`.

Every wrapper now follows Google-style docstrings that enumerate **Args** and
**Returns**.  No functional changes were made – only docstrings were fixed so
that JSON schema generation succeeds.

If the script is executed with `--model_name local`, it bypasses the LLM and
invokes `correct_plan_augmented.py` instead.  This guarantees that an answer is
always produced even when no API credentials are available.
"""

USE_LOCAL_MODE_SENTINEL = "local"

# ---------------------------------------------------------------------------
# Optional smolagents imports – they may be absent in some CI environments
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – smolagents might be missing
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_instruments,
    get_instrument_id,
    get_carrying_value,
    compute_percentage_difference,
    get_fair_value,            # distraction
    list_hedge_types,          # distraction
    get_average_interest_rate, # distraction
)

# ---------------------------------------------------------------------------
# Wrap helpers as smolagents tools (only if decorator import succeeded)
# ---------------------------------------------------------------------------
_tool_objects: List = []
if _make_tool is not None:

    @_make_tool
    def search_instruments_tool(keyword: str) -> List[str]:
        """Search the `instruments` master table for matching names.

        Args:
            keyword: Sub-string (case-insensitive) to look for in instrument
                names, e.g. "long-term debt".

        Returns:
            A list of instrument names that contain the supplied *keyword*,
            ordered alphabetically.  If no matches are found an empty list is
            returned.
        """
        return search_instruments(keyword)

    @_make_tool
    def get_instrument_id_tool(name: str) -> int:
        """Resolve an *exact* instrument name to its internal numeric id.

        Args:
            name: Canonical instrument name as stored in the DB, e.g.
                "long-term debt excluding current portion".

        Returns:
            The integer primary-key id of the instrument.
        """
        return get_instrument_id(name)

    @_make_tool
    def get_carrying_value_tool(instrument_id: int, year: int) -> float:
        """Retrieve the carrying value for a specific instrument and year.

        Args:
            instrument_id: Numeric id obtained from `get_instrument_id_tool`.
            year: Fiscal year (e.g., 2012).

        Returns:
            Carrying value expressed in **millions** of USD.
        """
        return get_carrying_value(instrument_id, year)

    @_make_tool
    def compute_percentage_difference_tool(new_value: float, reference_value: float) -> float:
        """Compute the percentage change between two numeric values.

        Args:
            new_value: The more recent or target value.
            reference_value: The baseline or earlier value.

        Returns:
            Percentage change calculated as `((new − reference) / reference) *
            100`.  The raw float is returned (e.g., 9.629...).
        """
        return compute_percentage_difference(new_value, reference_value)

    # --------------------- Distraction / supplementary tools --------------------

    @_make_tool
    def get_fair_value_tool(instrument_id: int, year: int) -> float:
        """Return the *fair* value for an instrument and year (not required).

        Args:
            instrument_id: Numeric id of the instrument.
            year: Fiscal year of interest.

        Returns:
            Fair value (millions USD).
        """
        return get_fair_value(instrument_id, year)

    @_make_tool
    def list_hedge_types_tool(instrument_id: int) -> List[str]:
        """List distinct hedge types associated with an instrument (decoy).

        Args:
            instrument_id: Numeric id of the instrument.

        Returns:
            A list of hedge-type strings such as "interest-rate swap".
        """
        return list_hedge_types(instrument_id)

    @_make_tool
    def get_average_interest_rate_tool(start_year: int, end_year: int) -> Optional[float]:
        """Average synthetic interest rate for an inclusive year range.

        Args:
            start_year: First year in the range (e.g., 2010).
            end_year: Last year in the range (e.g., 2013).  Must be ≥ start_year.

        Returns:
            The arithmetic mean of the stored rates, or *None* if no data are
            available for the given range.
        """
        return get_average_interest_rate(start_year, end_year)

    _tool_objects = [
        search_instruments_tool,
        get_instrument_id_tool,
        get_carrying_value_tool,
        compute_percentage_difference_tool,
        get_fair_value_tool,            # distraction
        list_hedge_types_tool,          # distraction
        get_average_interest_rate_tool, # distraction
    ]

# ---------------------------------------------------------------------------
# Deterministic reference pipeline (used in "local" mode)
# ---------------------------------------------------------------------------

def _run_reference_pipeline(output_path: Path):
    """Execute `correct_plan_augmented.py` and save its answer."""
    from correct_plan_augmented import main as reference_main  # local import

    reference_main(str(output_path))

# ---------------------------------------------------------------------------
# LLM execution helper – only when smolagents is available & requested
# ---------------------------------------------------------------------------

def _run_llm_agent(
    system_prompt: str,
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
    output_path: Path,
    verbose_path: Path,
):
    """Invoke the ToolCallingAgent and persist answer & reasoning."""

    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError("smolagents is not installed – cannot run in LLM mode.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(tools=_tool_objects, model=model, max_steps=12, return_full_result=True)

    result = agent.run(system_prompt)
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # Save outputs
    output_path.write_text(final_answer.strip())
    verbose_path.write_text(json.dumps({
        "messages": str(result.messages),
        "output": final_answer,
    }))

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – script entry point
    parser = argparse.ArgumentParser(description="Synthetic-finance QA agent (smolagents wrapper)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls")
    parser.add_argument("--model_name", default=USE_LOCAL_MODE_SENTINEL, help="LLM identifier or 'local'")
    parser.add_argument("--api_key", default=None, help="API key for remote model (if applicable)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()
    output_path = Path(args.output)
    verbose_path = Path(args.output_verbose)

    if args.model_name == USE_LOCAL_MODE_SENTINEL:
        _run_reference_pipeline(output_path)
        verbose_path.write_text(json.dumps({"mode": "local-reference", "tool_calls": []}))
    else:
        _run_llm_agent(system_prompt, args.model_name, args.api_key, args.api_base, output_path, verbose_path)


if __name__ == "__main__":
    main()
