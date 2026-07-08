import argparse
import json
import os
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Make sure the *augmented* SQLite database (expected by the tools) exists
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_database as _create_augmented_db

DB_PATH = "synthetic_finance.db"  # must stay in sync with tools_augmented.py


def _ensure_database() -> None:
    """(Re)create the SQLite DB if it is missing or does not match the
    augmented schema.  The check is lightweight – we simply look for a table
    that is *only* present in the augmented version of the schema.
    """

    if not os.path.exists(DB_PATH):
        _create_augmented_db(DB_PATH)
        return

    import sqlite3

    try:
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='commitment_categories';"
            )
            # If the query returns no row we are dealing with the *simple* schema
            needs_rebuild = cur.fetchone() is None
    except sqlite3.DatabaseError:
        # Corrupt / invalid SQLite file – rebuild from scratch
        needs_rebuild = True

    if needs_rebuild:
        _create_augmented_db(DB_PATH)


_ensure_database()  # Ensures DB is ready *before* importing the toolset

# ---------------------------------------------------------------------------
# 2️⃣  Import domain-specific tools and wrap them for smolagents
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: E402
from smolagents import Tool, ToolCallingAgent  # noqa: E402
from smolagents.models import OpenAIModel  # noqa: E402

from tools_augmented import (  # noqa: E402, pylint: disable=wrong-import-position
    list_commitment_categories as _list_categories,
    list_year_groups as _list_year_groups,
    get_amount_for_category_and_year_group as _amount_cat_year,
    get_explicit_total_amount as _explicit_total,
    aggregate_amount_across_years as _aggregate_across_years,
    calculate_percentage as _calc_percentage,
    # Noise / distractor tools ---------------------------------------------------
    list_available_sectors as _list_sectors,
    get_sector_projected_commitments as _sector_commitments,
)

# ---------------------------------------------------------------------------
# 3️⃣  smolagents Tool wrappers – each with a proper docstring so that the
#     JSON schema can be inferred automatically.
# ---------------------------------------------------------------------------


@_make_tool
def list_commitment_categories() -> List[str]:
    """Return every commitment category present in the database.

    Returns:
        A list of category names sorted alphabetically.
    """

    return _list_categories()


@_make_tool
def list_year_groups() -> List[str]:
    """Return the maturity-bucket labels (e.g. "2012", "total").

    Returns:
        A list of year-group labels ordered by their identifier.
    """

    return _list_year_groups()


@_make_tool
def get_amount_for_category_and_year_group(category: str, year_group: str) -> Optional[float]:
    """Return the disclosed amount for *category* in *year_group*.

    Args:
        category: Commitment category name (case-insensitive).
        year_group: Maturity bucket label (e.g. "2013-14", "total").

    Returns:
        The amount (in millions of USD) if available, otherwise ``None``.
    """

    return _amount_cat_year(category, year_group)


@_make_tool
def get_explicit_total_amount(category: str) -> float:
    """Return the value stored in the special "total" bucket for *category*.

    Args:
        category: Commitment category name.

    Returns:
        The grand-total amount (millions of USD) for that category.
    """

    return _explicit_total(category)


@_make_tool
def aggregate_amount_across_years(category: str, include_later: bool = True) -> float:
    """Sum individual maturity buckets for *category* (excluding the "total" row).

    Args:
        category: Commitment category name.
        include_later: Whether to include the bucket labelled "later".

    Returns:
        The aggregated amount in millions of USD.
    """

    return _aggregate_across_years(category, include_later)


@_make_tool
def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: Number of decimal places to keep (0 ⇒ nearest integer).

    Returns:
        A string like "46%" or "46.3%".
    """

    return _calc_percentage(part, whole, rounding)


# ------------------------------
# Noise / distractor tools
# ------------------------------


@_make_tool
def list_available_sectors() -> List[str]:
    """Return the economic sectors present in the *sector_commitments* table.

    Returns:
        A list of sector names.  Irrelevant for the main task.
    """

    return _list_sectors()


@_make_tool
def get_sector_projected_commitments(sector: str) -> float:
    """Return projected commitments for *sector* (decoy information).

    Args:
        sector: Sector name (case-insensitive).

    Returns:
        Projected amount in millions of USD.
    """

    return _sector_commitments(sector)


# ---------------------------------------------------------------------------
# 4️⃣  Helper – build a ToolCallingAgent wired with our tools
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent with every tool exposed above."""

    tool_objects: List[Tool] = [
        list_commitment_categories,
        list_year_groups,
        get_amount_for_category_and_year_group,
        get_explicit_total_amount,
        aggregate_amount_across_years,
        calculate_percentage,
        # Distractor tools -----------------------------
        list_available_sectors,
        get_sector_projected_commitments,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 5️⃣  CLI entry-point – run the agent and persist both the final answer and a
#    *serialisable* reasoning trace.
# ---------------------------------------------------------------------------


def _serialise(obj):
    """Fallback serialiser that converts non-serialisable objects to their string representation."""
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        if isinstance(obj, list):
            return [_serialise(x) for x in obj]
        return str(obj)


def main() -> None:  # noqa: D401 – simple imperative entry-point
    parser = argparse.ArgumentParser(description="Run the contractual-commitments QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning / tool-call trace will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute the agent
    # ------------------------------------------------------------------
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist the *answer* (trim leading / trailing whitespace)
    # ------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    # ------------------------------------------------------------------
    # 4️⃣  Persist a JSON-serialisable trace for debugging
    # ------------------------------------------------------------------
    verbose_payload = {
        "answer": result.output,
        "messages": _serialise(getattr(result, "messages", None)),
        "tool_calls": _serialise(getattr(result, "tool_calls", None)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
