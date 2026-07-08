import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
#  3rd-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – installed by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
#  Domain-specific functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_award_categories,
    get_years_for_award_category,
    get_vested_units,
    compute_average,
    # --- decoy helpers -----------------------------------------------------
    get_payout_units,
    compute_median,
)

###############################################################################
#  Wrap plain Python callables with the `@tool` decorator expected by           #
#  *smolagents*.  Each docstring MUST document **all** parameters so that      #
#  JSON-schema generation succeeds.                                            #
###############################################################################

@_tool
def list_available_award_categories_tool() -> List[str]:
    """Return every award-category name present in the dataset."""
    return list_available_award_categories()


@_tool
def get_years_for_award_category_tool(category_name: str) -> List[int]:
    """List fiscal years that have vested-unit data for a given award category.

    Args:
        category_name: The award-category name to inspect (e.g., "performance").
    Returns:
        A sorted list of fiscal years (integers) for which *vested* unit records
        exist for the specified category.
    """
    return get_years_for_award_category(category_name)


@_tool
def get_vested_units_tool(category_name: str, year: int) -> int:
    """Fetch the vested performance share-unit amount for *category* & *year*.

    Args:
        category_name: Award-category name (e.g., "performance").
        year: Fiscal year of interest (e.g., 2012).
    Returns:
        The number of vested performance share units for that combination.
    """
    return get_vested_units(category_name, year)


@_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to one decimal place.

    Args:
        values: A list of numeric values (ints or floats).
    Returns:
        The average of the supplied values, rounded to one decimal place.
    """
    return compute_average(values)

# ----------------------------- decoys ---------------------------------------

@_tool
def get_payout_units_tool(category_name: str, year: int) -> Optional[int]:
    """Return payout-unit information for a category/year if present.

    Args:
        category_name: Award-category name (e.g., "performance").
        year: Fiscal year (e.g., 2013).
    Returns:
        The number of payout units or *None* when no data exists.  (This tool is
        *not* needed to answer the main question and serves as a distraction.)
    """
    return get_payout_units(category_name, year)


@_tool
def compute_median_tool(values: List[float]) -> float:
    """Compute the median of a numeric list, rounded to two decimals.

    Args:
        values: List of numeric values.
    Returns:
        Median of the input list rounded to two decimal places.  (Decoy.)
    """
    return compute_median(values)

###############################################################################
#  Helper – assemble the agent                                                 #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objects = [
        list_available_award_categories_tool,
        get_years_for_award_category_tool,
        get_vested_units_tool,
        compute_average_tool,
        # --- decoys ---------------------------------------------------------
        get_payout_units_tool,
        compute_median_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,   # include tool-call traces in result.messages
        return_full_result=True,
    )

###############################################################################
#  CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Tool-Calling LLM agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # ------------------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for grading & debugging
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
