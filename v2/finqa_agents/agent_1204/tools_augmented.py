"""tools_augmented.py – Augmented tool-set that works with the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The design goal is to expose only *high-level* abstractions so that an agent
has to compose several tool calls to reach the final answer.  Direct SQL is
**not** available to the agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (hidden from the agent)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _open_db(db_path: Path | str | None = None) -> sqlite3.Connection:  # pragma: no cover
    """Open the SQLite database **read-only**.

    Using the URI with `mode=ro` guarantees that neither an agent nor the test
    harness can accidentally mutate the DB contents.
    """
    target = Path(db_path) if db_path else _DB_PATH
    uri = f"file:{target}?mode=ro"
    # NB: `detect_types` is left default (0) – we only deal with plain numbers.
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – *visible* to the agent.
# ---------------------------------------------------------------------------

def find_allowance_type(search_term: str) -> Dict[str, str]:
    """Return the *first* allowance type whose canonical *short code* or *full
    name* contains the given *search_term* (case-insensitive).

    The function is intentionally broad – the agent can supply fragments such
    as "borrowed" or full phrases like "allowance for borrowed funds used".

    Returns
    -------
    dict with keys:
        type_id    : int    – internal numeric identifier (needed by other tools).
        short_code : str    – canonical short code (e.g. "borrowed").
        full_name  : str    – descriptive label.
    """
    term = f"%{search_term.lower()}%"
    query = (
        "SELECT type_id, short_code, full_name\n"
        "FROM   allowance_types\n"
        "WHERE  LOWER(short_code) LIKE ?\n"
        "   OR  LOWER(full_name)  LIKE ?\n"
        "ORDER BY type_id\n"
        "LIMIT 1;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (term, term))
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No allowance type matches search term: {search_term!r}")

    type_id, short_code, full_name = row
    return {"type_id": int(type_id), "short_code": short_code, "full_name": full_name}


def get_allowance_amount_by_type_id(year: int, type_id: int) -> float:
    """Return the amount (in USD millions) for a given *year* and *type_id*.

    Parameters
    ----------
    year : int
        Fiscal year.
    type_id : int
        Numeric identifier obtained via `find_allowance_type()`.
    """
    query = (
        "SELECT amount\n"
        "FROM   allowances\n"
        "WHERE  year = ? AND type_id = ?;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (year, type_id))
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No allowance record for year {year} and type_id {type_id}.")

    return float(row[0])


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return *numerator* expressed as a percentage of *denominator*.

    The result is rounded to *decimals* decimal places and suffixed with a
    percent sign.  Raises `ZeroDivisionError` if *denominator* is zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")

    pct = numerator / denominator * 100.0
    format_spec = f".{decimals}f"
    return format(pct, format_spec) + "%"


# ------------------------- Distractor / Auxiliary tools --------------------

def list_reporting_currencies() -> List[str]:
    """Return ISO currency codes present in the *reporting_currencies* table."""
    with _open_db() as conn:
        cur = conn.execute("SELECT code FROM reporting_currencies ORDER BY code;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_allowance_fx_amount(year: int, search_term: str, currency: str) -> float:
    """Return an allowance amount for *year* expressed in *currency*.

    The function performs an *inner join* between *allowance_types* and
    *allowance_fx*.  It exists mainly as a *distractor* and is **not** needed
    for the shortest correct plan.
    """
    term = f"%{search_term.lower()}%"
    query = (
        "SELECT f.amount\n"
        "FROM   allowance_fx AS f\n"
        "JOIN   allowance_types AS t ON t.type_id = f.type_id\n"
        "WHERE  f.year = ?\n"
        "  AND  f.currency = ?\n"
        "  AND (LOWER(t.short_code) LIKE ? OR LOWER(t.full_name) LIKE ?)\n"
        "LIMIT 1;"
    )
    with _open_db() as conn:
        cur = conn.execute(query, (year, currency, term, term))
        row = cur.fetchone()

    if row is None:
        raise ValueError("No FX amount found for the provided parameters.")

    return float(row[0])
