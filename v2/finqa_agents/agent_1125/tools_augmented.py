import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

"""
Augmented Tools
==============
This module exposes a *larger* tool set that operates on the **augmented**
synthetic database created by `synthetic_db_generator_augmented.py`.
The schema is intentionally a bit more elaborate than the minimal one:

    movement_types               id  –  code  –  description
    award_movements_aug          year – movement_type (FK) – absolute_shares
    price_metrics                year – metric – value
    misc_noise                   id  –  note              (irrelevant)

The functions below are *purposefully* granular to force an agent to perform
several hops when solving the target task (computing the fair value of the
shares that vested in 2009).  A handful of extra utilities is included as
plausible distraction.
"""

DB_FILE = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a public tool)
# ---------------------------------------------------------------------------

def _connect(db_path: Path = Path(DB_FILE)) -> sqlite3.Connection:
    """Return a **read-only** connection to the SQLite database."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOLS – these are the callables an autonomous agent can invoke
# ---------------------------------------------------------------------------

def list_movement_types() -> List[Tuple[int, str]]:
    """Return the list of available movement types as `(id, code)` tuples."""
    with _connect() as conn:
        cur = conn.execute("SELECT id, code FROM movement_types ORDER BY id;")
        return [(row[0], row[1]) for row in cur.fetchall()]


def resolve_movement_type_id(code: str) -> Optional[int]:
    """Map a *movement type code* (e.g. 'vested') to its numeric `id`.

    If the code does not exist, `None` is returned.
    """
    code = code.strip().lower()
    with _connect() as conn:
        cur = conn.execute("SELECT id FROM movement_types WHERE LOWER(code) = ?;", (code,))
        row = cur.fetchone()
        return int(row[0]) if row else None


def get_award_movement_shares(year: int, movement_type_id: int) -> int:
    """Return the *absolute* share figure for the specified `year`
    and `movement_type_id`.  If no row exists, **0** is returned.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT absolute_shares
            FROM award_movements_aug
            WHERE year = ? AND movement_type = ?;
            """,
            (year, movement_type_id),
        )
        row = cur.fetchone()
        return int(row[0]) if row else 0


def list_available_years() -> List[int]:
    """Return the list of *years* for which award movement data exists."""
    with _connect() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM award_movements_aug ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]


def list_price_metrics(year: int) -> List[str]:
    """Return all metric names available for the given `year` in `price_metrics`."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT DISTINCT metric FROM price_metrics WHERE year = ? ORDER BY metric;", (year,)
        )
        return [str(r[0]) for r in cur.fetchall()]


def get_price_metric(year: int, metric: str) -> float:
    """Return the numeric `value` for the given *metric* in the specified `year`.

    Raises `ValueError` if the (year, metric) combination is not present.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT value FROM price_metrics WHERE year = ? AND metric = ?;", (year, metric)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric}' not found for year {year}.")
        return float(row[0])

# ---------------------------------------------------------------------------
# Distraction / non-essential helpers (may lure an inattentive agent!)
# ---------------------------------------------------------------------------

def fetch_misc_note(note_id: int) -> str:
    """Return a *noise* note from the `misc_noise` table (pure distraction)."""
    with _connect() as conn:
        cur = conn.execute("SELECT note FROM misc_noise WHERE id = ?;", (note_id,))
        row = cur.fetchone()
        return str(row[0]) if row else ""


def random_misc_notes(limit: int = 5) -> List[str]:
    """Return up to `limit` random notes from `misc_noise` (irrelevant data)."""
    limit = max(1, min(limit, 10))  # cap to a sensible range
    with _connect() as conn:
        cur = conn.execute(
            "SELECT note FROM misc_noise ORDER BY RANDOM() LIMIT ?;", (limit,)
        )
        return [r[0] for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# Smoke-test (executed only when run directly)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Movement types:", list_movement_types())
    vested_id = resolve_movement_type_id("vested")
    print("'vested' id:", vested_id)
    if vested_id is not None:
        shares_2009 = get_award_movement_shares(2009, vested_id)
        print("Vested shares 2009:", shares_2009)
    print("Available price metrics 2009:", list_price_metrics(2009))
    price = get_price_metric(2009, "wa_mv_vesting")
    print("Weighted-avg vesting price 2009:", price)
