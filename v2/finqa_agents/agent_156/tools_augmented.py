import os
import sqlite3
from typing import List, Tuple, Dict

# Location of the SQLite database.  Can be overridden at runtime via an
# environment variable so the evaluation harness can decide where the DB lives.
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Low-level helpers (internal use – *not* exposed as tools).
###############################################################################

def _execute_sql(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SQL query against the finance DB and return the full result set."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{DB_PATH}'. Make sure you ran the "
            "appropriate database generator first."
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# TOOL SET – These functions are what the agent will be allowed to call.
###############################################################################

def list_companies() -> List[str]:
    """Return the list of all company names available in the database."""
    rows = _execute_sql("SELECT name FROM companies ORDER BY name;")
    return [r[0] for r in rows]


def get_company_id(company_name: str) -> int:
    """Translate a human company name into its internal numeric identifier."""
    rows = _execute_sql(
        "SELECT id FROM companies WHERE name = ?;", (company_name,)
    )
    if not rows:
        raise ValueError(f"Company '{company_name}' not found in database.")
    return rows[0][0]


def list_financial_categories() -> List[str]:
    """Return the list of all financial metric names that exist in the DB."""
    rows = _execute_sql("SELECT name FROM financial_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Translate a financial category name (e.g., 'Interest Expense') into its ID."""
    rows = _execute_sql(
        "SELECT id FROM financial_categories WHERE name = ?;", (category_name,)
    )
    if not rows:
        raise ValueError(f"Category '{category_name}' not found in database.")
    return rows[0][0]


def get_quarterly_amounts(company_id: int, category_id: int, year: int) -> List[float]:
    """Fetch the four quarterly numbers for a given company / metric / year.

    Returns a list ordered as [Q1, Q2, Q3, Q4]. If less than four rows exist, an
    exception is raised so that the caller can handle data-quality problems.
    """
    rows = _execute_sql(
        """
        SELECT quarter, amount_million
        FROM quarterly_financials
        WHERE company_id = ? AND category_id = ? AND year = ?
        ORDER BY CASE quarter
            WHEN 'Q1' THEN 1 WHEN 'Q2' THEN 2 WHEN 'Q3' THEN 3 WHEN 'Q4' THEN 4
            ELSE 5 END;
        """,
        (company_id, category_id, year),
    )
    if len(rows) != 4:
        raise ValueError(
            f"Expected 4 quarterly rows but found {len(rows)} for company_id={company_id}, "
            f"category_id={category_id}, year={year}."
        )
    return [row[1] for row in rows]


def aggregate_annual_total(quarterly_amounts: List[float]) -> float:
    """Sum quarterly figures into an annual total (in millions)."""
    return sum(quarterly_amounts)


def calculate_percentage_growth(start_amount: float, end_amount: float) -> str:
    """Compute the percentage growth from start_amount to end_amount.

    The result is rounded to the nearest whole percent and returned as a string
    with a '%' suffix (e.g., '44%').
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing growth rate.")
    growth_rate = (end_amount - start_amount) / start_amount
    return f"{int(round(growth_rate * 100))}%"

###############################################################################
# Additional *distractor* tools – not necessary for the optimal solution but
# available to potentially mislead less-robust agents.
###############################################################################

def get_random_revenue_fact(year: int) -> str:
    """Return a made-up motivational quote that looks like a financial fact.

    This tool purposefully provides irrelevant information. It exists to widen
    the tool space so that the agent must learn to pick the *right* tools.
    """
    sample_facts: Dict[int, str] = {
        2010: "In 2010, the energy sector saw double-digit growth in emerging markets.",
        2011: "By 2011, shale explorations contributed significantly to top-line figures.",
        2009: "The 2009 downturn pressured margins across the oil-field service chain.",
    }
    return sample_facts.get(year, "No interesting revenue fact for this year.")
