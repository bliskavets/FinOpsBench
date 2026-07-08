"""tools_augmented.py – Higher-level helper functions that sit on top of the *augmented* synthetic_finance.db.

Compared with the original tools.py, this module exposes a richer – and somewhat noisier – API surface.
The goal is to force an agent to reason through several hops while still keeping the answer reachable.
All numeric values are expressed in *millions* of U.S. dollars unless explicitly stated otherwise.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


@lru_cache(maxsize=1)
def _conn() -> sqlite3.Connection:  # pragma: no cover
    """Return a read-only SQLite connection to the synthetic database."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ===========================================================================
# 1. Entity-level helpers
# ===========================================================================

def list_entities() -> List[str]:
    """Return a case-sensitive list of *all* entity names present in the DB."""
    cur = _conn().execute("SELECT name FROM entities ORDER BY name COLLATE NOCASE;")
    return [row[0] for row in cur.fetchall()]


def get_entity_id(name: str) -> int:
    """Return the primary-key ID for a given entity name (case-insensitive)."""
    cur = _conn().execute("SELECT id FROM entities WHERE lower(name)=lower(?);", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown entity name: '{name}'.")
    return int(row[0])


# ===========================================================================
# 2. Obligation helpers – work via the *breakdown* table so one must aggregate.
# ===========================================================================

def get_obligation_components(entity_name: str, year: int) -> List[Tuple[str, float]]:
    """Return a list of (component, amount_millions) for the given entity/year.

    Internally this table stores two components (principal / interest) in
    arbitrary currency; however, the *amount_millions* column is already in
    USD, so we can just surface it.
    """
    sql = """
        SELECT ob.component, ob.amount_millions
          FROM obligation_breakdown AS ob
          JOIN obligations         AS o  ON (o.id = ob.obligation_id)
          JOIN entities            AS e  ON (e.id = o.entity_id)
         WHERE lower(e.name)=lower(?) AND o.year = ?;
    """
    cur = _conn().execute(sql, (entity_name, year))
    rows = cur.fetchall()
    if not rows:
        raise ValueError(f"No obligation components for entity='{entity_name}', year={year}.")
    return [(row[0], float(row[1])) for row in rows]


def get_total_obligation(entity_name: str, year: int) -> float:
    """Return the *sum* of all components for the specified entity & year."""
    components = get_obligation_components(entity_name, year)
    total = sum(amount for _, amount in components)
    return round(total, 2)


# ===========================================================================
# 3. Aggregate / convenience helpers – may distract the agent
# ===========================================================================

def get_obligations_for_year(year: int) -> List[Tuple[str, float]]:
    """Return a list of (entity_name, total_amount_millions) for *all* entities in a year."""
    sql = """
        SELECT e.name, SUM(ob.amount_millions)
          FROM obligations AS o
          JOIN obligation_breakdown AS ob ON (ob.obligation_id = o.id)
          JOIN entities AS e                ON (e.id            = o.entity_id)
         WHERE o.year = ?
         GROUP BY e.name
         ORDER BY e.name COLLATE NOCASE;
    """
    cur = _conn().execute(sql, (year,))
    return [(row[0], float(row[1])) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# 4. FX helpers (irrelevant for the main task – potential distractions)
# ---------------------------------------------------------------------------

def get_fx_rate(date: str, currency: str) -> float:
    """Return the USD per unit FX rate for *currency* on *date* (YYYY-MM-DD)."""
    sql = "SELECT usd_rate FROM fx_rates WHERE date=? AND currency=?;"
    cur = _conn().execute(sql, (date, currency))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No FX data for {currency=} on {date}.")
    return float(row[0])


def convert_amount(amount: float, from_currency: str, to_currency: str, date: str) -> float:
    """Convert *amount* (in *from_currency*) into *to_currency* on *date*.

    Currently *to_currency* must be "USD" – this is enforced to keep the logic minimal.
    """
    if to_currency.upper() != "USD":
        raise NotImplementedError("Only conversions into USD are supported in this mini helper.")
    if from_currency.upper() == "USD":
        return amount  # noop
    rate = get_fx_rate(date, from_currency.upper())
    return round(amount * rate, 4)

# ---------------------------------------------------------------------------
# End of file
