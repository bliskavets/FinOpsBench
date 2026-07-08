import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
#                     CONFIGURATION & LOW-LEVEL DB ACCESS
# ---------------------------------------------------------------------------
# Consumers may override the default location of the finance DB by exporting
# the environment variable ``FINANCE_DB_PATH``.  The augmented generator writes
# to the same default filename, so keeping the name is fine.
DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    # URI magic allows us to open the file in read-only mode (safer for tooling
    # that might run concurrently).
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#                                TOOL HELPERS
# ---------------------------------------------------------------------------

def resolve_entity(name: str) -> int:
    """Return the internal *entity_id* that corresponds to *name* (CI-insensitive).

    Parameters
    ----------
    name : str
        The human-readable name that appears in the disclosure (e.g.
        "netapp inc ."  or  "s&p 500 information technology").  Comparison is
        carried out in a case-insensitive manner and multiple consecutive
        whitespace characters are normalised.
    """
    norm = " ".join(name.lower().split())  # squash repeated spaces
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT entity_id FROM entities WHERE lower(name) = ?",
        (norm,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown entity name: {name!r}")
    return int(row[0])


def list_all_entities(prefix: str = "") -> List[str]:
    """Return *all* entity names (optionally filtered by a case-insensitive prefix).

    This is mostly a convenience / distraction helper so that an agent can
    inspect what is available.  It is *not* necessary to solve the task.
    """
    conn = _get_connection()
    cur = conn.cursor()
    if prefix:
        cur.execute(
            "SELECT name FROM entities WHERE lower(name) LIKE ? ORDER BY name ASC",
            (prefix.lower() + "%",),
        )
    else:
        cur.execute("SELECT name FROM entities ORDER BY name ASC")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_fiscal_dates_for_range(start: str, end: str) -> List[str]:
    """Return fiscal-date *labels* that fall between *start* and *end* (inclusive).

    The labels are expected to be strings such as ``"4/09"`` – the *lexical*
    ordering therefore corresponds to the chronological ordering for the
    disclosure table we generated.  This tool exists solely to introduce an
    extra navigation step (and to provide potential confusion).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT date_label
          FROM fiscal_dates
         WHERE date_label >= ? AND date_label <= ?
         ORDER BY date_label
        """,
        (start, end),
    )
    dates = [r[0] for r in cur.fetchall()]
    conn.close()
    return dates


def fetch_cumulative_return(entity_id: int, date_label: str) -> float:
    """Return the cumulative total return for *entity_id* at *date_label*."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cr.value
          FROM cumulative_returns cr
          JOIN fiscal_dates fd ON fd.date_id = cr.date_id
         WHERE cr.entity_id = ? AND fd.date_label = ?
        """,
        (entity_id, date_label),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cumulative-return record for entity_id={entity_id} on {date_label}."
        )
    return float(row[0])


def compute_difference(a: float, b: float, *, decimals: int = 2) -> float:
    """Return *a − b* rounded to *decimals* decimal places."""
    return round(a - b, decimals)


# ----------------------------------------------------------------------------
#                         COMPLETELY IRRELEVANT DISTRACTIONS
# ----------------------------------------------------------------------------

def get_random_daily_close(entity_name: str) -> float:
    """Return a random *closing price* from the (irrelevant) daily_prices table.

    The helper is a red-herring – it pulls a single random row.  Not needed for
    the real task but could tempt an unwary agent.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT close
          FROM daily_prices dp
          JOIN entities e ON e.entity_id = dp.entity_id
         WHERE lower(e.name) = lower(?)
         ORDER BY RANDOM() LIMIT 1
        """,
        (entity_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No daily-price data available for entity {entity_name!r} (as expected)."
        )
    return float(row[0])
