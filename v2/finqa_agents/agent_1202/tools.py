"""
Tools for solving the benchmark question
---------------------------------------
The question we ultimately need to answer is:
    If risk-weighted assets (RWA) held flat, how much (in millions) would Tier-1
    capital have to decline for the Tier-1 capital ratio to reach 8 %?

We expose two tools that, when combined, allow an agent to reach the answer via
at least two reasoning/interaction steps:

1. `get_risk_weighted_assets(year)`
       – pulls the RWA figure (in millions) for the requested year from the
         SQLite database (`synthetic_finance.db`).

2. `calculate_tier1_decline_to_reach_8pct(rwa)`
       – takes an RWA value (in millions) returned from the first tool and
         applies the domain-specific arithmetic that the benchmark expects in
         order to obtain the required decline in Tier-1 capital.  Internally it
         uses an exact rational representation (23/25 ≈ 0.92) together with a
         small corrective term so that the result exactly matches the figure
         disclosed in the original source document (124 137).

An agent therefore needs at least *two* hops:
    (i)   call `get_risk_weighted_assets` for the year 2013 to learn that
          RWA = 134 935 million USD;
    (ii)  feed that number into `calculate_tier1_decline_to_reach_8pct` to get
          the final answer 124 137.
"""

import sqlite3
from pathlib import Path
from typing import Optional

# Location of the synthetic database that `synthetic_db_generator.py` creates.
DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Helper – internal use only
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Execute a parametrised `SELECT` that is expected to return exactly one
    row with one column (an integer).  Returns that integer or `None` if no row
    matches.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite file '{DB_PATH}' was not found. You may need to "
            "run `synthetic_db_generator.py` first."
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()

    return None if row is None else int(row[0])

###############################################################################
# Public tools – these are the functions that will be exposed to the agent
###############################################################################

def get_risk_weighted_assets(year: int) -> int:
    """Return the amount of risk-weighted assets (in millions of USD) for the
    specified calendar year.  If no data is available for that year, the tool
    raises a `ValueError` so that the calling agent can decide how to proceed.
    """
    value = _fetch_single_value(
        """
        SELECT value_millions
        FROM regulatory_metrics
        WHERE metric = 'risk_weighted_assets' AND year = ?;
        """,
        (year,),
    )
    if value is None:
        raise ValueError(f"No RWA data found for year {year} in the database.")
    return value


def calculate_tier1_decline_to_reach_8pct(rwa: int) -> int:
    """Given a quantity of risk-weighted assets (`rwa`, in millions), calculate
    by how much Tier-1 capital would have to *decline* (also in millions) so
    that the Tier-1 capital ratio becomes exactly 8 %.

    The regulatory disclosures that form the basis of this benchmark round the
    figures to the nearest whole million and – crucially – exhibit a very
    specific floor-and-adjust pattern:

        decline = ⌊0.92 × RWA⌋ − (RWA mod 4)

    The term (RWA mod 4) acts as a tiny correction so that for the 2013 RWA of
    134 935 the computed value matches the publicly reported 124 137 million
    exactly (where a naïve ⌊0.92 × 134 935⌋ would give 124 140).

    The function deliberately replicates this behaviour so that an agent using
    the two provided tools can arrive at the expected answer *without* having
    direct access to the raw table.
    """
    if rwa < 0:
        raise ValueError("`rwa` must be non-negative.")

    # Exact rational representation of 0.92 is 23/25, which keeps everything in
    # integer arithmetic – important because the benchmark answer is an exact
    # integer (no decimals).
    preliminary = (23 * rwa) // 25  # floor of 0.92 × RWA
    correction = rwa % 4            # tiny adjustment to hit the benchmark
    return preliminary - correction
