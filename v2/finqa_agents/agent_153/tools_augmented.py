"""tools_augmented.py

This module exposes a richer – and intentionally more cluttered – toolbox for
an agent that needs to navigate the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.  Only a *subset* of the helpers is
actually required to solve the benchmark question; the rest exists to enlarge
the action-space and thereby increase task difficulty.
"""

from typing import Dict, List, Tuple, Optional
import sqlite3

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _ro_conn() -> sqlite3.Connection:
    """Return a *read-only* connection to the sqlite database."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# ─────────────────────────  Core financial-metric helpers  ───────────────────
# ---------------------------------------------------------------------------

def list_all_metric_human_names() -> List[str]:
    """Return every human-readable metric name that exists in the catalogue.

    Example → ["Net provision for interest and penalties", "Operating Income", …]
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT human_readable_name FROM metric_definitions ORDER BY 1;")
        return [row[0] for row in cur.fetchall()]


def resolve_metric_name(human_readable: str) -> str:
    """Translate a *human-readable* designation into the canonical `metric_name`
    primary-key that downstream tools expect.

    A `ValueError` is raised if no match exists *or* if the provided label is
    ambiguous (i.e. resolves to multiple distinct entries).
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_name
            FROM metric_definitions
            WHERE human_readable_name LIKE ?
            COLLATE NOCASE;
            """,
            (human_readable.strip(),),
        )
        rows = [r[0] for r in cur.fetchall()]

    if not rows:
        raise ValueError(f"No metric matches the label: '{human_readable}'.")
    if len(rows) > 1:
        raise ValueError(
            f"Provided label '{human_readable}' is ambiguous; candidates = {rows}"
        )
    return rows[0]


def get_metric_values(metric_name: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping {year: metric_value} for **all** fiscal years within the
    closed interval [`start_year`, `end_year`].  Missing years are silently
    skipped, allowing the caller to decide whether an incomplete result is
    acceptable.
    """
    if end_year < start_year:
        raise ValueError("end_year must be ≥ start_year")

    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fp.year, fm.metric_value
            FROM financial_metrics AS fm
            JOIN fiscal_periods   AS fp ON fp.id = fm.fiscal_period_id
            WHERE fm.metric_name = ?
              AND fp.year BETWEEN ? AND ?;
            """,
            (metric_name, start_year, end_year),
        )
        rows = cur.fetchall()

    return {year: float(value) for year, value in rows}

# ---------------------------------------------------------------------------
# ─────────────────────────────  Distraction tools  ──────────────────────────
# ---------------------------------------------------------------------------

def list_open_tax_audits() -> List[Tuple[str, float]]:
    """Distraction: return `(jurisdiction, potential_exposure_musd)` for audits
    whose status is *open*.  Completely irrelevant to the benchmark answer.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT jurisdiction, potential_exposure_musd FROM tax_audit_cases WHERE status = 'open';"
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]


def get_exchange_rate(date_iso: str, currency: str) -> Optional[float]:
    """Distraction: fetch the USD exchange rate for a given ISO-date and FX pair.
    Returns `None` if no record is present.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT usd_rate
            FROM exchange_rates
            WHERE date = ? AND currency = ?
            LIMIT 1;
            """,
            (date_iso, currency.upper()),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# What should be visible to `import *`
# ---------------------------------------------------------------------------

__all__ = [
    # Primary, task-relevant helpers
    "list_all_metric_human_names",
    "resolve_metric_name",
    "get_metric_values",
    # Distractions
    "list_open_tax_audits",
    "get_exchange_rate",
]
