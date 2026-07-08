import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
This module exposes a *richer* set of tools that operate on the augmented
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The individual tools purposefully provide only *partial* information so that an
agent must chain multiple calls (multi-hop reasoning) to reach a final answer.

Each public function contains a concise natural-language docstring.  All SQL
access remains encapsulated – agents cannot run arbitrary SQL.
"""

_DB_PATH = "synthetic_finance.db"  # default location – overwrite via monkey-patching if needed


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:  # noqa: ANN001 – keep signature simple for agents
    """Return a cached connection to the synthetic finance database."""
    return sqlite3.connect(_DB_PATH)


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:  # noqa: D401
    """Thin wrapper around conn.execute returning all rows."""
    cur = _get_conn().execute(query, params)
    return cur.fetchall()


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – each with a plain-English docstring
# ---------------------------------------------------------------------------

def list_investment_categories() -> List[str]:
    """Return the names of all investment categories stored in the database."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def list_snapshot_dates(category: str) -> List[str]:
    """Return a chronologically sorted list of ISO dates for which *category* has a balance."""
    rows = _fetchall(
        """
        SELECT b.date
        FROM balances AS b
        JOIN categories AS c ON c.id = b.category_id
        WHERE LOWER(c.name) = LOWER(?)
        ORDER BY b.date;
        """,
        (category,),
    )
    return [r[0] for r in rows]


def get_balance_on_date(category: str, date: str) -> float:
    """Return the balance for *category* on a specific ISO date (YYYY-MM-DD)."""
    rows = _fetchall(
        """
        SELECT b.balance
        FROM balances AS b
        JOIN categories AS c ON c.id = b.category_id
        WHERE LOWER(c.name) = LOWER(?) AND b.date = ?;
        """,
        (category, date),
    )
    if not rows:
        raise ValueError(f"No balance found for category '{category}' on {date}")
    return float(rows[0][0])


def get_first_and_last_dates_for_year(category: str, year: int) -> Tuple[str, str]:
    """Return the earliest and latest snapshot dates available for *category* in *year*.

    Example:  get_first_and_last_dates_for_year("level 3", 2018) -> ("2018-01-01", "2018-12-31")
    """
    dates_in_year = [d for d in list_snapshot_dates(category) if d.startswith(f"{year}-")]
    if not dates_in_year:
        raise ValueError(f"No snapshots for '{category}' in {year}")
    return min(dates_in_year), max(dates_in_year)


def compute_percentage_change(start_balance: float, end_balance: float) -> float:
    """Compute percentage change from *start_balance* to *end_balance* (negative means decrease)."""
    if start_balance == 0:
        raise ZeroDivisionError("start_balance cannot be zero when computing percentage change")
    return ((end_balance - start_balance) / start_balance) * 100.0


# ---------------------------------------------------------------------------
# DISTRACTOR / SUPPLEMENTARY TOOLS – might tempt an agent but are not required
# ---------------------------------------------------------------------------

def get_average_balance_for_year(category: str, year: int) -> float:
    """Return the arithmetic mean of all monthly balances for *category* during *year*."""
    rows = _fetchall(
        """
        SELECT AVG(b.balance)
        FROM balances AS b
        JOIN categories AS c ON c.id = b.category_id
        WHERE LOWER(c.name) = LOWER(?) AND b.date LIKE ?;
        """,
        (category, f"{year}-%"),
    )
    return float(rows[0][0]) if rows and rows[0][0] is not None else float("nan")


def get_random_finance_tip() -> str:
    """Return a random, irrelevant finance tip (pure distraction)."""
    import random

    tips = [
        "Diversification is the only free lunch in finance.",
        "Past performance is not indicative of future results.",
        "Watch out for hidden fund fees.",
        "Rebalance your portfolio regularly to maintain your risk profile.",
        "Dollar-cost averaging can reduce the impact of volatility."
    ]
    return random.choice(tips)
