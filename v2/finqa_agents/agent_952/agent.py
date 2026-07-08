import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as e:  # pragma: no cover – smolagents is expected in the eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from e

# ---------------------------------------------------------------------------
# Domain-specific tool functions – imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_sections,
    get_categories_in_section,
    get_amount_for_category_year,
    calculate_percentage,
    list_years,
    get_metadata_value,
    get_random_category,
)

###############################################################################
# Helper: wrap underlying Python functions in *smolagents* Tool objects
###############################################################################


@_tool
def list_sections_tool() -> List[str]:
    """Return the distinct financial statement sections available."""
    return list_sections()


@_tool
def get_categories_in_section_tool(section: str) -> List[str]:
    """Return all category names that belong to a given section.

    Args:
        section: The section name to inspect (case-insensitive), e.g. ``"Other Income & Expense"``.

    Returns:
        A sorted list of category names contained in *section*.
    """
    return get_categories_in_section(section)


@_tool
def get_amount_for_category_year_tool(category: str, year: int) -> float:
    """Return the numeric amount for a given category and fiscal year.

    Args:
        category: Exact (case-insensitive) category name; e.g. ``"interest and dividend income"``.
        year: Four-digit fiscal year, e.g. ``2011``.

    Returns:
        The amount in USD. ``NaN`` is returned when the (category, year) pair does not exist.
    """
    result = get_amount_for_category_year(category, year)
    # Return NaN instead of None to keep JSON serialisable for LLMs
    return float("nan") if result is None else result


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Compute ``(part / whole) * 100`` rounded to a given number of decimals.

    Args:
        part: Numerator of the fraction.
        whole: Denominator of the fraction (must be non-zero).
        decimals: Number of decimal places to round the result to. Defaults to ``2``.

    Returns:
        The percentage value as a float.
    """
    return calculate_percentage(part, whole, decimals)


# --------------------- supplementary / distractor tools --------------------


@_tool
def list_years_tool() -> List[int]:
    """Return fiscal years present in the structured data."""
    return list_years()


@_tool
def get_metadata_value_tool(key: str) -> Optional[str]:
    """Fetch an arbitrary metadata value (usually irrelevant).

    Args:
        key: Metadata key string.

    Returns:
        The corresponding metadata value or ``None`` if the key does not exist.
    """
    return get_metadata_value(key)


@_tool
def get_random_category_tool() -> str:
    """Return a random category name (for exploration / distraction)."""
    return get_random_category()


###############################################################################
# Build the ToolCallingAgent – unless running in offline "DRY_RUN" mode
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to all tools defined in this file."""

    tools = [
        list_sections_tool,
        get_categories_in_section_tool,
        get_amount_for_category_year_tool,
        calculate_percentage_tool,
        list_years_tool,
        get_metadata_value_tool,
        get_random_category_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        return_full_result=True,
    )


###############################################################################
# Deterministic fallback (used when env var DRY_RUN="1")
###############################################################################

def _deterministic_answer() -> str:
    """Compute the correct answer without an LLM – handy for automated tests."""
    interest = get_amount_for_category_year("interest and dividend income", 2011)
    total = get_amount_for_category_year("total other income and expense", 2011)
    pct = round((interest / total) * 100)
    return str(int(pct))


###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry-point
    """Run the LLM agent (or deterministic fallback) and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Offline deterministic mode – useful for CI / unit tests
    # ---------------------------------------------------------------------
    if os.environ.get("DRY_RUN", "0") == "1":
        answer = _deterministic_answer()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "dry_run", "answer": answer}))
        return

    # ---------------------------------------------------------------------
    # Normal mode – invoke LLM through *smolagents*
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    agent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    result = agent.run(system_prompt)
    # ``result`` is a ToolResult; its ``output`` attribute holds the final answer.
    final_answer = result.output if hasattr(result, "output") else str(result)

    # Persist outputs
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "messages": str(result.messages) if hasattr(result, "messages") else None,
        "raw": final_answer,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
