import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – provided in evaluation env
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set) ----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_category_id,
    get_reported_commitment_amount,
    snap_down_to_quarter_million,
    get_home_equity_share_pct,
    apply_percentage,
    round_to_single_decimal,
    list_commitment_categories,
    get_average_reported_commitment,
)

# ---------------------------------------------------------------------------
# Wrap low-level helpers as smolagents *Tool* objects ------------------------
# (Every docstring MUST describe *all* parameters so that smolagents can build
# a JSON schema for the tool.)
# ---------------------------------------------------------------------------

@make_tool
def lookup_category_id_tool(category_name: str) -> Optional[int]:
    """Return the primary-key identifier for a commitment category.

    Args:
        category_name: The case-insensitive name of the commitment category
            (e.g. "consumer", "commercial real estate").

    Returns:
        The integer identifier used internally by the database, or ``None``
        if the category does not exist.
    """
    return lookup_category_id(category_name)


@make_tool
def get_reported_commitment_amount_tool(category: str, year: int) -> Optional[float]:
    """Fetch the publicly reported (whole-million rounded) unfunded commitment.

    Args:
        category: Commitment category to look-up (case-insensitive).
        year: Fiscal year of interest.

    Returns:
        The amount in millions of USD, or ``None`` if the combination is not
        present in the database.
    """
    return get_reported_commitment_amount(category, year)


@make_tool
def snap_down_to_quarter_million_tool(value: float) -> float:
    """Snap *value* down to the nearest 0.25-million increment.

    Args:
        value: Whole-million figure published in the disclosure.

    Returns:
        The underlying quarter-million value that would round back to
        *value* using half-up whole-million rounding.
    """
    return snap_down_to_quarter_million(value)


@make_tool
def get_home_equity_share_pct_tool() -> float:
    """Return the percentage share for consumer home-equity lines.

    No arguments are required because the disclosure explicitly states the
    share (80 %).

    Returns:
        ``80.0`` – the percentage share that consumer home-equity lines of
        credit represent of total consumer unfunded commitments.
    """
    return get_home_equity_share_pct()


@make_tool
def apply_percentage_tool(value: float, pct: float) -> float:
    """Calculate *pct* percent of *value*.

    Args:
        value: The base amount on which the percentage will be applied.
        pct: The percentage to apply (e.g. ``80`` for 80 %).

    Returns:
        ``value * (pct / 100)``
    """
    return apply_percentage(value, pct)


@make_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round *value* to one decimal place using conventional rounding.

    Args:
        value: The numeric value to round.

    Returns:
        The rounded value with exactly one digit after the decimal point.
    """
    return round_to_single_decimal(value)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (included to enlarge the search space) ----
# ---------------------------------------------------------------------------

@make_tool
def list_commitment_categories_tool() -> List[str]:
    """List every commitment category available in the database.

    Returns:
        An alphabetically-sorted list of category names.
    """
    return list_commitment_categories()


@make_tool
def get_average_reported_commitment_tool(category: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the average reported commitment for *category* between two years.

    Args:
        category: Commitment category to average.
        start_year: First fiscal year in the inclusive range.
        end_year: Last fiscal year in the inclusive range.

    Returns:
        The arithmetic mean of the reported figures, or ``None`` if no rows
        satisfy the criteria.
    """
    return get_average_reported_commitment(category, start_year, end_year)


# The complete list of Tool objects exposed to the agent runtime -------------
TOOLS: List[Tool] = [
    lookup_category_id_tool,
    get_reported_commitment_amount_tool,
    snap_down_to_quarter_million_tool,
    get_home_equity_share_pct_tool,
    apply_percentage_tool,
    round_to_single_decimal_tool,
    # extras / distractors
    list_commitment_categories_tool,
    get_average_reported_commitment_tool,
]

# ---------------------------------------------------------------------------
# Build the tool-calling agent ------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our tools.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (may be ``None`` if env-set).
        api_base: Optional alternate API base URL.

    Returns:
        An instance of ``ToolCallingAgent`` ready for execution.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent, persist both the short answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent result")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": result.messages,  # smolagents messages are JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
