import sqlite3
from typing import List, Union

"""
tools_augmented.py
------------------
Richer set of abstractions for interacting with the *augmented* synthetic
finance database.  The design purposefully splits the retrieval of a single
piece of information into several smaller hops so that an LLM agent has to
chain multiple tool calls together ("benchmark name –> id –> raw cents –>
dollars –> maths") in order to reach the final answer.

Only a subset of these utilities are strictly required for the target task,
but additional ones are provided to add lateral branches that could distract
naïve planning strategies.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query against the SQLite database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Core tools – these are the building blocks required for the correct plan.
# ---------------------------------------------------------------------------

def get_benchmark_id_by_name(benchmark_name: str) -> int:
    """
    Return the unique identifier for a benchmark given its *exact* name.

    Example
    -------
    >>> get_benchmark_id_by_name("wti crude oil")  # → 1 (for instance)
    """
    rows = _query_db(
        "SELECT id FROM benchmarks WHERE lower(name) = lower(?) LIMIT 1;",
        (benchmark_name,),
    )
    if not rows:
        raise ValueError(f"Benchmark '{benchmark_name}' not found in the database.")
    return rows[0][0]


def get_price_cents(benchmark_id: int, year: int) -> int:
    """
    Fetch the *raw* yearly average price for a benchmark **in U.S. cents**.

    The function purposefully exposes the value in cents (rather than dollars)
    so that callers have to perform a unit-conversion step using another tool.
    """
    rows = _query_db(
        """
        SELECT price_cents FROM yearly_prices
        WHERE benchmark_id = ? AND year = ?
        LIMIT 1;
        """,
        (benchmark_id, year),
    )
    if not rows:
        raise ValueError(
            f"Price for benchmark_id={benchmark_id} in year={year} not present."
        )
    return rows[0][0]


def convert_cents_to_dollars(price_cents: int) -> float:
    """Convert an integer number of cents into its dollar equivalent."""
    return price_cents / 100.0


def calculate_percentage_change(start_price: float, end_price: float) -> float:
    """
    Compute percentage change from *start_price* to *end_price*.

    Returned value is positive for increases and negative for decreases.
    """
    if start_price == 0:
        raise ValueError("start_price cannot be zero when calculating percentage change.")
    return (end_price - start_price) / start_price * 100.0

# ---------------------------------------------------------------------------
# Supplementary / decoy tools – not needed for the answer but available.
# ---------------------------------------------------------------------------

def list_benchmarks_by_category(category: str) -> List[str]:
    """
    Return all benchmark names that fall under a given category (e.g. "crude").
    """
    rows = _query_db(
        "SELECT name FROM benchmarks WHERE lower(category) = lower(?);",
        (category,),
    )
    return [r[0] for r in rows]


def get_regional_demand_index(region: str, year: int) -> float:
    """
    Fetch the synthetic demand index for a geographical region and a year.

    Completely irrelevant to the current evaluation question but intentionally
    exposed so that the agent has the potential to explore non-useful paths.
    """
    rows = _query_db(
        "SELECT demand_index FROM regional_indices WHERE region = ? AND year = ? LIMIT 1;",
        (region.upper(), year),
    )
    if not rows:
        raise ValueError(f"Demand index for region={region} year={year} is unavailable.")
    return rows[0][0]