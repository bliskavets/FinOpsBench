import sqlite3
from typing import List, Tuple, Optional

"""
A richer collection of abstractions that sit on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The guiding idea behind this toolkit is to force an agent to chain multiple
calls in order to reconstruct the numerical inputs that ultimately lead to the
percentage asked in the question.  Several helper utilities are therefore
split into smaller, composable pieces (e.g. an agent must first translate a
category *name* into its internal numeric identifier before it can retrieve
amounts for a given period).

Additional “side-quest” tools are exposed as mild distractions — they return
valid data yet are irrelevant for solving the particular task.  Nothing in the
API reveals the final answer directly; an agent must orchestrate the correct
sequence of calls to compute the desired result.
"""

###############################################################################
# Global configuration                                                         #
###############################################################################

DB_PATH = "synthetic_finance.db"  # Location used by the augmented generator

###############################################################################
# Low-level helpers (not intended to be called by an LLM directly, hence the   #
# leading underscore)                                                          #
###############################################################################

def _connect():
    """Obtain a *read-only* SQLite connection — write operations are disabled
    via `uri=true&mode=ro` so that an agent cannot tamper with the dataset."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

###############################################################################
# Public Tool 1: discover all available obligation categories                  #
###############################################################################

def list_all_categories() -> List[str]:
    """Return the human-readable names of every obligation category in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM categories ORDER BY name;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

###############################################################################
# Public Tool 2: fuzzy search inside category names                            #
###############################################################################

def search_categories(keyword: str) -> List[str]:
    """Case-insensitive search returning category names that *contain* the
    supplied keyword.  Useful when the agent only knows a fragment of the
    wording appearing in the question."""
    keyword = f"%{keyword.lower()}%"
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM categories
        WHERE lower(name) LIKE ?
        ORDER BY name;
        """,
        (keyword,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

###############################################################################
# Public Tool 3: translate a category *name* into its internal numeric id      #
###############################################################################

def get_category_id(category_name: str) -> int:
    """Return the primary-key id associated to `category_name`.
    Raises a ValueError if the category cannot be found."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id FROM categories WHERE name = ?;", (category_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown obligation category: '{category_name}'")
    return int(row[0])

###############################################################################
# Public Tool 4: list all reporting periods                                    #
###############################################################################

def list_reporting_periods() -> List[str]:
    """Return the canonical labels for the time buckets (periods) stored in the
    DB – e.g. “Less than 1 year”, “1-3 years”, …"""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT label FROM periods ORDER BY sort_order;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

###############################################################################
# Public Tool 5: obtain the amount due for a given *category id* & period      #
###############################################################################

def get_amount_due(category_id: int, period_label: str) -> float:
    """Return the monetary amount (same units as stored in DB) that is due for
    the supplied `(category_id, period_label)` pair."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id FROM periods WHERE label = ?;", (period_label,))
    period_row = cur.fetchone()
    if period_row is None:
        conn.close()
        raise ValueError(f"Unknown period label: '{period_label}'")
    period_id = period_row[0]

    cur.execute(
        """
        SELECT amount
        FROM   contractual_obligations
        WHERE  category_id = ? AND period_id = ?;
        """,
        (category_id, period_id),
    )
    amount_row = cur.fetchone()
    conn.close()
    if amount_row is None:
        raise ValueError("No data for the given (category, period) pair")
    return float(amount_row[0])

###############################################################################
# Public Tool 6: retrieve the *total* obligations for a category id            #
###############################################################################

def get_total_obligations(category_id: int) -> float:
    """Return the aggregate amount across *all* periods for the given category
    id.  Internally this consults the SQL view `obligation_totals`."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT total_amount
        FROM obligation_totals
        WHERE category_id = ?;
        """,
        (category_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Category id not found inside obligation_totals view")
    return float(row[0])

###############################################################################
# Public Tool 7: generic utility to format a percentage                        #
###############################################################################

def format_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` expressed as a percentage string with the desired
    precision (default one decimal place), e.g. “26.4%”."""
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage – denominator is 0")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"

###############################################################################
# Distraction Tool 8: list categories that belong to a specific sector         #
# (irrelevant for answering the target question but potentially tempting)      #
###############################################################################

def list_categories_by_sector(sector_name: str) -> List[str]:
    """Return the category names that share the provided `sector_name`.  Not
    necessary for the main task but may appear useful at first glance."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM categories
        WHERE sector = ?
        ORDER BY name;
        """,
        (sector_name,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]

###############################################################################
# Distraction Tool 9: fetch a random data point from an unrelated noise row    #
###############################################################################

def get_random_noise_obligation() -> Tuple[str, str, float]:
    """Return a *random* (category_name, period_label, amount) triple where the
    category is flagged as a “noise” entry by virtue of *not* belonging to the
    Insurance, Financing, Operations or Procurement sectors.  Purely
    distractive; has no bearing on the final answer."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.name, p.label, co.amount
        FROM   contractual_obligations co
        JOIN   categories c ON c.id = co.category_id
        JOIN   periods    p ON p.id = co.period_id
        WHERE  c.sector NOT IN ('Insurance', 'Financing', 'Operations', 'Procurement')
        ORDER  BY RANDOM()
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        # The dataset *should* contain noise rows, but guard anyway.
        return ("N/A", "N/A", 0.0)
    return (row[0], row[1], float(row[2]))
