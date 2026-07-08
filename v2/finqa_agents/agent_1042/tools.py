import os
import sqlite3
from typing import Optional

# Helper to locate the database file. The harness will always name it
# ``synthetic_finance.db`` but we allow an environment override so that the
# same tools can be reused in the augmented setting.

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_single_value(sql: str, params: tuple) -> Optional[int]:
    """Internal helper that executes *sql* with *params* and returns the first
    column of the first row, or ``None`` if no row was found.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools that the agent can call
# ---------------------------------------------------------------------------

def get_total_route_miles(fiscal_year: int) -> int:
    """Return the total route miles of the railroad network for *fiscal_year*.

    A *route mile* represents one mile of railroad track within the network,
    regardless of the number of tracks on that route.  The figure returned
    includes miles owned by the company as well as miles operated under
    trackage-rights or lease agreements.
    """
    miles = _query_single_value(
        "SELECT total_route_miles FROM railroad_network_stats WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    if miles is None:
        raise ValueError(f"No data found for fiscal year {fiscal_year}")
    return miles


def get_owned_route_miles(fiscal_year: int) -> int:
    """Return the number of route miles that are owned by the company for *fiscal_year*.

    This excludes any mileage the company merely operates via trackage rights or
    leases. It counts only the miles for which the company holds ownership
    title.
    """
    miles = _query_single_value(
        "SELECT owned_route_miles FROM railroad_network_stats WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    if miles is None:
        raise ValueError(f"No data found for fiscal year {fiscal_year}")
    return miles