from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *smolagents*-compatible tool layer that simply re-exports the helper
functions defined in ``tools_augmented.py``.  Each public callable is wrapped
with ``@_make_tool`` so that the *smolagents* runtime can (1) discover the
function signature, (2) auto-generate the JSON schema, and (3) invoke the
function when the LLM chooses to do so.

IMPORTANT:  The *smolagents* decorator parses the function **docstring** to
build the JSON schema.  Every *parameter* appearing in the signature **must**
be documented or a ``DocstringParsingException`` is raised.  The previous
version of this file omitted the description for several arguments – most
notably ``years`` in ``get_buckets_longer_than_tool`` – which caused an
import-time failure inside ``agent_runner.py``.  All docstrings have now been
completed to satisfy the parser.
"""

from pathlib import Path
from typing import List
import sqlite3

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (undecorated)
# ---------------------------------------------------------------------------
from tools_augmented import (
    DB_PATH,  # type: ignore
    list_available_buckets,
    get_buckets_longer_than,
    list_commitment_categories,
    get_amount_for_category_and_bucket,
    get_total_amount_for_category,
    calculate_percentage,
    format_percentage,
    get_operating_leases_total,
    get_purchase_obligations_long_dated,
)

# DB creation utilities so the database can be built lazily on first use
from synthetic_db_generator_augmented import create_schema, populate_reference_data

# ---------------------------------------------------------------------------
# Internal helper – ensure the SQLite DB exists before any query executes
# ---------------------------------------------------------------------------

def _ensure_database_exists() -> None:  # pragma: no cover
    """Create and populate the SQLite database **iff** it is missing.

    The evaluation harness may import this tool layer in a fresh environment
    where the file referenced by ``tools_augmented.DB_PATH`` is absent.  To
    guarantee that subsequent SQL queries succeed we recreate the database on
    the fly the very first time a tool is called.
    """
    db_file = Path(DB_PATH)
    if db_file.exists():
        return

    if db_file.parent != Path('.'):
        db_file.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        create_schema(conn)
        populate_reference_data(conn)

# ---------------------------------------------------------------------------
# Wrapped tools – each one calls ``_ensure_database_exists`` before delegating
# ---------------------------------------------------------------------------

@_make_tool
def list_available_buckets_tool() -> List[str]:
    """Return every time-bucket label appearing in the commitments disclosure.

    Returns:
        A list of bucket names (e.g. ``["2015", "2016", "after_2019"]``).
    """
    _ensure_database_exists()
    return list_available_buckets()


@_make_tool
def get_buckets_longer_than_tool(years: int) -> List[str]:
    """Return bucket names whose contractual horizon is **strictly greater** than *years*.

    Args:
        years: Threshold expressed in number of years.  For example ``5`` will
            return the bucket(s) that capture maturities occurring more than
            five years in the future.

    Returns:
        A list of bucket names representing those long-dated maturities.
    """
    _ensure_database_exists()
    return get_buckets_longer_than(years)


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return all commitment-category labels found in the disclosure table.

    Returns:
        A list of commitment categories such as ``["credit facilities", ...]``.
    """
    _ensure_database_exists()
    return list_commitment_categories()


@_make_tool
def get_amount_for_category_and_bucket_tool(category: str, bucket: str) -> float:
    """Return the numeric amount (in millions of USD) for a given table cell.

    Args:
        category: Commitment-category name (row label).
        bucket:   Time-bucket identifier (column label).

    Returns:
        The amount in **millions of dollars** for the specified (category, bucket)
        cell.  If the original disclosure shows a dash/blank the function
        returns ``0.0``.
    """
    _ensure_database_exists()
    return get_amount_for_category_and_bucket(category, bucket)


@_make_tool
def get_total_amount_for_category_tool(category: str) -> float:
    """Return the *grand total* amount for a commitment category.

    Args:
        category: Commitment-category name whose grand total is requested.

    Returns:
        Total amount (millions of USD) across all maturity buckets.
    """
    _ensure_database_exists()
    return get_total_amount_for_category(category)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute a percentage and round it to the requested precision.

    Args:
        part:     Numerator of the fraction.
        whole:    Denominator of the fraction.
        decimals: Number of decimal places to round to (default ``1``).

    Returns:
        ``part / whole * 100`` rounded to *decimals* decimal places.
    """
    return calculate_percentage(part, whole, decimals)


@_make_tool
def format_percentage_tool(pct: float) -> str:
    """Format a numeric percentage according to disclosure convention.

    Args:
        pct: Percentage value (e.g. ``0.6`` or ``12.3``).

    Returns:
        A human-readable string such as ``".6%"`` (for values <1%) or
        ``"12.3%"``.
    """
    return format_percentage(pct)


# ---- Distractor / noise tools -------------------------------------------

@_make_tool
def get_operating_leases_total_tool() -> float:
    """Return total operating-lease commitments (irrelevant to the main task).

    Returns:
        Total operating-lease commitments expressed in millions of USD.
    """
    _ensure_database_exists()
    return get_operating_leases_total()


@_make_tool
def get_purchase_obligations_long_dated_tool() -> float:
    """Return purchase obligations that mature *after* five years (decoy).

    Returns:
        Purchase-obligation amount (millions of USD) with maturity > 5 years.
    """
    _ensure_database_exists()
    return get_purchase_obligations_long_dated()

# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_buckets_tool,
    get_buckets_longer_than_tool,
    list_commitment_categories_tool,
    get_amount_for_category_and_bucket_tool,
    get_total_amount_for_category_tool,
    calculate_percentage_tool,
    format_percentage_tool,
    # Distractors -----------------------------------------------------------
    get_operating_leases_total_tool,
    get_purchase_obligations_long_dated_tool,
]
