"""tools_augmented.py – augmented tool-layer (step-6)

This module exposes a richer set of high-level, *read-only* helper functions
("tools") that an autonomous agent can call in order to navigate the more
complex database produced by `synthetic_db_generator_augmented.py`.

Only these functions are visible to the agent – raw SQL access is *not*
permitted.  Internally we still rely on SQLite but the connection is opened in
read-only mode so that no state can be mutated by mistake.
"""

from typing import Dict, List
import sqlite3

# By convention the database lives in the project root under this name.
DB_PATH = "synthetic_finance.db"

# ────────────────────────────────────────────────────────────────────────────
# Internal helpers (NOT exported as tools)
# ────────────────────────────────────────────────────────────────────────────

def _get_connection(path: str = DB_PATH) -> sqlite3.Connection:
    """Return a **read-only** SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# ────────────────────────────────────────────────────────────────────────────
# Public tools – the agent sees *only* the functions that follow.
# Each carries a concise yet explicit docstring describing its contract.
# ────────────────────────────────────────────────────────────────────────────


def list_company_names() -> List[str]:
    """Return the list of all company names present in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_company_id_by_name(company_name: str) -> int:
    """Return the internal numeric identifier for *company_name*.

    Raises a ValueError if the company is absent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown company '{company_name}'.")
    return int(row[0])


def list_fiscal_years_for_company(company_id: int) -> List[int]:
    """Return all fiscal-year numbers on record for the specified *company_id* (ascending)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT year FROM fiscal_years WHERE company_id = ? ORDER BY year", (company_id,)
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_tax_benefit_components(company_id: int, year: int) -> Dict[str, float]:
    """Return a mapping {component_type → amount_million} for the given company & fiscal year.

    Example component types: "increase_current", "decrease_settlement", "balance_end", …
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.component_type, c.amount_million
            FROM tax_benefit_components AS c
            JOIN fiscal_years          AS fy ON fy.fy_id = c.fy_id
            WHERE fy.company_id = ? AND fy.year = ?
            """,
            (company_id, year),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"No component records for company_id={company_id}, year={year}.")
    return {ctype: float(amount) for ctype, amount in rows}


def get_component_amount(company_id: int, year: int, component_type: str) -> float:
    """Return the *amount_million* for the requested component.  Raises if absent."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.amount_million
            FROM tax_benefit_components AS c
            JOIN fiscal_years AS fy ON fy.fy_id = c.fy_id
            WHERE fy.company_id = ? AND fy.year = ? AND c.component_type = ?
            """,
            (company_id, year, component_type),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Component '{component_type}' absent for company_id={company_id}, year={year}."
        )
    return float(row[0])


def calculate_difference(new_value: float, old_value: float) -> float:
    """Return *new_value − old_value* rounded to one decimal place (amounts in millions)."""
    return round(new_value - old_value, 1)


# ────────────────────────────────────────────────────────────────────────────
# Additional (distractor) tools – these are *not* required to answer the
# target question but they add noise so that an agent must reason carefully.
# ────────────────────────────────────────────────────────────────────────────


def get_total_positive_movements(company_id: int, year: int) -> float:
    """Return the sum of *positive* component amounts (>0) for the given year.
    Useful for analysing trends but irrelevant to the target question.
    """
    comps = get_tax_benefit_components(company_id, year)
    return round(sum(a for a in comps.values() if a > 0), 1)


def compare_year_end_balances(company1: str, company2: str, year: int) -> str:
    """Return a text statement comparing two companies' year-end balances.
    Not necessary for the task but may distract a less focused agent.
    """
    cid1, cid2 = get_company_id_by_name(company1), get_company_id_by_name(company2)
    bal1 = get_component_amount(cid1, year, "balance_end")
    bal2 = get_component_amount(cid2, year, "balance_end")
    bigger = company1 if bal1 > bal2 else company2
    return (
        f"In {year}, {bigger} held the larger gross unrecognised tax benefit balance: "
        f"{bal1 if bigger == company1 else bal2} million USD."
    )