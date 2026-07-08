import sqlite3
from typing import List, Dict, Any

"""
A richer, multi-step tool layer that sits on top of the augmented synthetic_finance.db
schema created by `synthetic_db_generator_augmented.py`.

The schema (recap):
  entities(id, legal_name, country, sector)
  financial_statements(id, entity_id, statement_date, audited)
  line_items(id, statement_id, item_name, amount_million)
  forex_rates(id, fx_date, ccy, rate)

Only light-weight, domain–oriented helpers are exposed; direct SQL access by an
agent is *not* available.  The correct answer is obtainable, but it typically
requires four or more tool invocations (entity → statement → items → maths).
"""

DB_PATH = "synthetic_finance.db"  # default location – may be overridden for tests

# ---------------------------------------------------------------------------
# Low-level helpers (internal)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Any:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for parameters: {params}")
        return row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Tools that may be useful to the agent
# ---------------------------------------------------------------------------

# --- Stage 1: entity exploration ------------------------------------------------------

def find_entity_id(legal_name: str) -> int:
    """Return the internal numeric ID of a legal entity given its exact name."""
    q = "SELECT id FROM entities WHERE legal_name = ?"
    return _fetch_one(q, (legal_name,))


def get_entity_sector(legal_name: str) -> str:
    """Return the sector (e.g. Technology, Insurance) in which the entity operates."""
    q = "SELECT sector FROM entities WHERE legal_name = ?"
    return _fetch_one(q, (legal_name,))

# --- Stage 2: locate a specific financial statement ----------------------------------

def get_financial_statement_id(entity_id: int, statement_date: str) -> int:
    """Return the statement header ID for *entity_id* on *statement_date* (ISO)."""
    q = (
        "SELECT id FROM financial_statements "
        "WHERE entity_id = ? AND statement_date = ?"
    )
    return _fetch_one(q, (entity_id, statement_date))


def list_statement_dates(entity_id: int) -> List[str]:
    """Return all available statement dates for the given entity, sorted ascending."""
    q = (
        "SELECT statement_date FROM financial_statements "
        "WHERE entity_id = ? ORDER BY statement_date"
    )
    rows = _fetch_all(q, (entity_id,))
    return [r[0] for r in rows]

# --- Stage 3: access line items -------------------------------------------------------

def get_line_item_amount_million(statement_id: int, item_name: str) -> float:
    """
    Fetch the *amount_million* for a given *item_name* (case-insensitive)
    within a specific statement.
    """
    q = (
        "SELECT amount_million FROM line_items "
        "WHERE statement_id = ? AND lower(item_name) = lower(?)"
    )
    return float(_fetch_one(q, (statement_id, item_name)))


def list_line_items(statement_id: int) -> Dict[str, float]:
    """Return a mapping of {item_name -> amount_million} for the statement."""
    q = "SELECT item_name, amount_million FROM line_items WHERE statement_id = ?"
    rows = _fetch_all(q, (statement_id,))
    return {name: amt for name, amt in rows}

# --- Stage 4: numeric helpers ---------------------------------------------------------

def compute_debt_to_asset_ratio(total_liabilities: float, total_assets: float, precision: int = 2) -> float:
    """Standard debt-to-asset ratio rounded to *precision* decimal places."""
    if total_assets == 0:
        raise ZeroDivisionError("Total assets cannot be zero.")
    ratio = total_liabilities / total_assets
    return round(ratio, precision)

# --- Distractor / additional tools ----------------------------------------------------

def list_supported_currencies() -> List[str]:
    """Return distinct currency codes available in the FX rate table."""
    q = "SELECT DISTINCT ccy FROM forex_rates ORDER BY ccy"
    rows = _fetch_all(q)
    return [r[0] for r in rows]


def get_fx_rate(fx_date: str, ccy: str) -> float:
    """Return the FX rate for *ccy* on *fx_date* (ISO)."""
    q = "SELECT rate FROM forex_rates WHERE fx_date = ? AND ccy = ?"
    return float(_fetch_one(q, (fx_date, ccy)) )
