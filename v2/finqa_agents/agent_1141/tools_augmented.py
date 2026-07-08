import sqlite3
from typing import List, Tuple, Dict, Any

"""
This module exposes a *subset* of the capabilities that exist in the
augmented synthetic database produced by `synthetic_db_generator_augmented.py`.
The surface deliberately forces multi-hop reasoning:

1. The agent first has to discover which company from the scenario it is
   interested in (the scenario text talks about Aon).
2. It then has to list the fiscal years that are available for that company.
3. Finally it must fetch the revenue for every year and determine the
   maximum value on its own.

Several distraction helpers are also offered – they are valid tools but are
*not* required for the optimal solution path and can even lead to an
incorrect answer if used blindly (e.g. returning the highest revenue across
all companies, thereby selecting a different company).
"""

###############################################################################
# Low-level connection helper                                                #
###############################################################################

DB_PATH = "synthetic_finance.db"  # default location; can be overridden by kwargs


def _connect(db_path: str = DB_PATH):
    """Internal helper that opens a read-only SQLite connection."""
    # For robustness open in read-write but the DB is local anyway.
    return sqlite3.connect(db_path)

###############################################################################
#                         TOOL IMPLEMENTATIONS                               #
###############################################################################

# --------------- Primary tools that form the correct path ------------------ #

def list_companies(db_path: str = DB_PATH) -> List[str]:
    """Return alphabetically sorted company names contained in the database."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_fiscal_years_for_company(company_name: str, db_path: str = DB_PATH) -> List[int]:
    """Return all fiscal years for which *income statements* exist for the
    specified company. The years are sorted ascending."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fs.fiscal_year
            FROM financial_statements AS fs
            JOIN companies AS c ON c.id = fs.company_id
            WHERE c.name = ? AND fs.statement_type = 'income_statement'
            ORDER BY fs.fiscal_year ASC;
            """,
            (company_name,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"Company '{company_name}' not found or has no income statements.")
    return [r[0] for r in rows]


def get_revenue(company_name: str, fiscal_year: int, db_path: str = DB_PATH) -> float:
    """Fetch the *revenue* item amount for the given company and fiscal year.

    Raises
    ------
    ValueError
        If either the company or the fiscal year does not exist.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT isi.amount
            FROM income_statement_items AS isi
            JOIN financial_statements AS fs ON fs.id = isi.statement_id
            JOIN companies AS c ON c.id = fs.company_id
            WHERE c.name = ? AND fs.fiscal_year = ? AND isi.item_name = 'revenue';
            """,
            (company_name, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Revenue not found for company '{company_name}' in year {fiscal_year}."
        )
    return float(row[0])


def compare_revenues(company_name: str, year1: int, year2: int, db_path: str = DB_PATH) -> Tuple[int, float]:
    """Compare the revenue of *year1* and *year2* for the given company.

    Returns a tuple ``(year_with_higher_revenue, higher_revenue_value)``. If the
    revenues are equal the earlier year is considered to be the winner.
    """
    rev1 = get_revenue(company_name, year1, db_path)
    rev2 = get_revenue(company_name, year2, db_path)
    if rev1 >= rev2:
        return year1, rev1
    return year2, rev2

# ------------------------- Distraction helpers ----------------------------- #

def get_highest_revenue_across_all_companies(db_path: str = DB_PATH) -> Tuple[str, int, float]:
    """Return the company name, year and amount corresponding to *the* highest
    revenue found **globally** in the database.

    Warning: This function will *not* yield the correct answer for the given
    scenario question because it may return a different company than the one
    described. It exists solely as a potential pitfall for models that try to
    take shortcuts.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.name, fs.fiscal_year, isi.amount
            FROM income_statement_items AS isi
            JOIN financial_statements AS fs ON fs.id = isi.statement_id
            JOIN companies AS c ON c.id = fs.company_id
            WHERE isi.item_name = 'revenue'
            ORDER BY isi.amount DESC
            LIMIT 1;
            """
        )
        row = cur.fetchone()
    if row is None:
        raise RuntimeError("Database contains no revenue data.")
    return row[0], int(row[1]), float(row[2])


# ------------------------------ Utilities ---------------------------------- #

def pretty_print_company_financials(company_name: str, db_path: str = DB_PATH) -> str:
    """Return a multi-line string with a small income-statement style view for
    debugging purposes. **Not required** for solving the task.
    """
    years = list_fiscal_years_for_company(company_name, db_path)
    lines = [f"Income statement – {company_name}"]
    for yr in years:
        rev = get_revenue(company_name, yr, db_path)
        lines.append(f"  {yr}: revenue = {rev}")
    return "\n".join(lines)
