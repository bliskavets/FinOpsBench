import sqlite3
from typing import List, Union, Tuple

"""
Augmented toolset for interacting with the synthetic finance database that was
built by *synthetic_db_generator_augmented.py*.

The tools have intentionally been split into fairly small, orthogonal units so
that answering even a straightforward question requires several hops.  A few
extra utilities which are **not** required for the ground-truth solution are
exported as well – their presence should make it less obvious which path is the
correct one.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    # `mode=ro` ensures nothing can be mutated during tool usage.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _category_id_from_alias(name_or_alias: str) -> Tuple[int, str]:
    """Resolve *name_or_alias* (case-insensitive) to `(category_id, canonical_name)`.

    Raises ValueError if the identifier cannot be resolved.
    """
    query = """
        SELECT ac.id, ac.name
          FROM asset_category ac
          LEFT JOIN alias_map am ON am.category_id = ac.id
         WHERE LOWER(ac.name) = LOWER(?) OR LOWER(am.alias) = LOWER(?)
         LIMIT 1
    """
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(query, (name_or_alias, name_or_alias))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Unknown asset category or alias: {name_or_alias}")
    return int(row[0]), row[1]

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def resolve_asset_category(name_or_alias: str) -> str:
    """Return the *canonical* name for the supplied alias/identifier."""
    _cid, canonical = _category_id_from_alias(name_or_alias)
    return canonical


def list_fiscal_years(category_identifier: str) -> List[int]:
    """List all fiscal years for which securitisation data exists for *category_identifier*."""
    cid, _ = _category_id_from_alias(category_identifier)

    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT fiscal_year FROM securitization_amounts WHERE category_id = ? ORDER BY fiscal_year ASC",
        (cid,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_securitization_amount(category_identifier: str, fiscal_year: int) -> int:
    """Return the amount securitised (in millions) for *category_identifier* in *fiscal_year*."""
    cid, _ = _category_id_from_alias(category_identifier)

    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT amount_mn FROM securitization_amounts
                    WHERE category_id = ? AND fiscal_year = ?""",
        (cid, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No securitisation record for {category_identifier!r} in fiscal year {fiscal_year}."
        )
    return int(row[0])


def add_numbers(numbers: Union[List[Union[int, float]], tuple]) -> Union[int, float]:
    """Return the arithmetic sum of *numbers* (helper calculator)."""
    if not isinstance(numbers, (list, tuple)):
        raise TypeError("numbers must be a list or tuple")
    total = 0
    for n in numbers:
        if not isinstance(n, (int, float)):
            raise TypeError("all elements must be numeric")
        total += n
    return total

# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not needed for the gold solution)
# ---------------------------------------------------------------------------

def get_default_rate(category_identifier: str, fiscal_year: int) -> float:
    """Return the default rate (percentage) for the given category & year."""
    cid, _ = _category_id_from_alias(category_identifier)
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT default_rate FROM credit_performance WHERE category_id = ? AND fiscal_year = ?",
        (cid, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No credit performance data for the specified inputs.")
    return float(row[0])


def list_collateralised_trades(category_identifier: str, limit: int = 10) -> List[dict]:
    """Return up to *limit* random collateralised trades for the given category."""
    cid, canonical = _category_id_from_alias(category_identifier)
    conn = _ro_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT trade_date, notional_mn
                 FROM collateralised_trades
                WHERE category_id = ?
             ORDER BY RANDOM()
                LIMIT ?""",
        (cid, limit),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"category": canonical, "trade_date": d, "notional_mn": n} for d, n in rows]
