import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – expected to be available inside the evaluation image
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError:  # pragma: no cover
    sys.exit(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` and retry."
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_data,
    list_categories_for_year,
    get_payment_amount,
    get_adjustment_amount,
    get_core_categories,
    compute_percentage,
)

###############################################################################
# Wrap each helper with `@make_tool` so the LLM can call it through the plugin
###############################################################################


@make_tool
def list_years_with_data_tool() -> List[int]:
    """Return every fiscal year for which *any* payment data exists in the DB."""

    return list_years_with_data()


@make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return all category names recorded for a given year.

    Args:
        year: Fiscal year of interest (e.g. ``2013``).

    Returns:
        A list of category strings such as ``"deferred_acquisition_payments"``.
    """

    return list_categories_for_year(year)


@make_tool
def get_payment_amount_tool(year: int, category_name: str) -> float:
    """Return the *payment* amount for a specific year & category.

    Args:
        year: Fiscal year (e.g. ``2013``).
        category_name: Exact payment category (case-sensitive).

    Returns:
        Amount in millions of U.S. dollars.
    """

    return get_payment_amount(year, category_name)


@make_tool
def get_adjustment_amount_tool(year: int, adjustment_type: str) -> float:
    """Return the adjustment amount (may be negative) for a specific year.

    Args:
        year: Fiscal year (e.g. ``2013``).
        adjustment_type: Adjustment identifier, e.g. ``"cash_compensation_expense"``.

    Returns:
        Amount in millions of U.S. dollars.
    """

    return get_adjustment_amount(year, adjustment_type)


@make_tool
def get_core_categories_tool() -> List[str]:
    """Return the list of category names flagged as *core* metrics in the DB."""

    return get_core_categories()


@make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Convert a ratio into a formatted percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of decimal places to include (default ``1``).

    Returns:
        Percentage as a string, e.g. ``"56.8%"``.
    """

    return compute_percentage(part, whole, decimals)


###############################################################################
# Helper to build the ToolCallingAgent instance wired with the wrappers above
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a configured ``ToolCallingAgent`` object."""

    tool_objects = [
        list_years_with_data_tool,
        list_categories_for_year_tool,
        get_payment_amount_tool,
        get_adjustment_amount_tool,
        get_core_categories_tool,
        compute_percentage_tool,
    ]

    model_backend = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model_backend,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# JSON-serialisation helpers
###############################################################################

def _serialise_message(msg):
    """Convert ChatMessage or other complex objects into JSON-serialisable dicts."""
    try:
        # smolagents ChatMessage exposes .role and .content compatible with OpenAI
        return {"role": msg.role, "content": msg.content}
    except AttributeError:
        # Fallback – just cast to string
        return str(msg)


###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID for the OpenAI backend")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose reasoning / message trace – ensure JSON serialisable
    verbose_payload = {
        "final_answer": result.output,
        "messages": [_serialise_message(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()