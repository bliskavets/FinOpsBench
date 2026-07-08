import sqlite3
from typing import List, Tuple, Dict, Any

DB_PATH = "synthetic_finance.db"  # must match the path used by the generator

# ---------------------------------------------------------------------------
# INTERNAL HELPERS
# ---------------------------------------------------------------------------

def _get_connection():
    """Open a *new* sqlite3 connection to the augmented synthetic database."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple[Any, ...]):
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (the agent will see only the docstrings & function signatures)
# ---------------------------------------------------------------------------


def get_company_sales_local(company_name: str, year: int) -> Dict[str, Any]:
    """
    Return the *reported* yearly sales amount **in the original currency** for
    the specified company and year.

    Parameters
    ----------
    company_name : str
        Name of the company (case-insensitive).
    year : int
        Fiscal year.

    Returns
    -------
    dict with keys:
        amount   – numeric sales value *as originally reported* (float)
        currency – 3-letter ISO currency code (str)

    Raises
    ------
    ValueError if no matching record exists.
    """
    row = _fetch_one(
        """
        SELECT sr.amount, sr.currency_code
        FROM sales_reports sr
        JOIN companies c ON c.id = sr.company_id
        WHERE LOWER(c.name) = LOWER(?) AND sr.year = ?
        """,
        (company_name, year),
    )
    if row is None:
        raise ValueError(f"No local sales found for {company_name} in {year}.")
    amount, currency = row
    return {"amount": float(amount), "currency": currency}


def convert_to_usd(amount: float, currency_code: str, year: int) -> float:
    """
    Convert a monetary *amount* from the given currency into USD for the
    specified year.

    Behind the scenes the function looks up the annual average exchange rate
    contained in the `currency_rates` table.

    Parameters
    ----------
    amount : float
        Monetary value expressed in `currency_code` units.
    currency_code : str
        3-letter ISO currency code (e.g. "EUR", "GBP").
    year : int
        Fiscal year that corresponds to the `amount`.

    Returns
    -------
    float – the amount expressed in USD.

    Raises
    ------
    ValueError if no FX rate is available.
    """
    if currency_code.upper() == "USD":
        return float(amount)

    row = _fetch_one(
        """SELECT usd_rate FROM currency_rates WHERE currency_code = ? AND year = ?""",
        (currency_code.upper(), year),
    )
    if row is None:
        raise ValueError(f"No USD conversion rate for {currency_code} in {year}.")
    usd_rate = float(row[0])
    return float(amount) * usd_rate


def list_all_companies() -> List[str]:
    """
    Return the list of **all** company names present in the database.
    Useful for exploration; not strictly required for the target question.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_company_segments(company_name: str) -> List[str]:
    """
    Return the business segment names associated with the given company. This
    tool is intentionally *irrelevant* for the core financial calculation but
    may distract a reasoning chain.
    """
    query = (
        """
        SELECT s.name
        FROM segments s
        JOIN company_segments cs ON cs.segment_id = s.id
        JOIN companies c ON c.id = cs.company_id
        WHERE LOWER(c.name) = LOWER(?)
        """
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name,))
        return [row[0] for row in cur.fetchall()]


def get_total_sales_usd_for_year(year: int) -> float:
    """
    Return the *aggregate* USD-denominated sales for **all** companies recorded
    for the specified year. The computation internally converts each local
    currency figure to USD first.

    Primarily included as a distractor / exploration helper.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sr.amount, sr.currency_code
            FROM sales_reports sr
            WHERE sr.year = ?
            """,
            (year,),
        )
        total = 0.0
        rows = cur.fetchall()
        for amount, curcode in rows:
            if curcode == "USD":
                total += amount
            else:
                fx = _fetch_one(
                    "SELECT usd_rate FROM currency_rates WHERE currency_code = ? AND year = ?",
                    (curcode, year),
                )
                if fx is None:
                    continue  # silently ignore unknown currencies (noise)
                total += amount * fx[0]
        return round(total, 4)

# Convenience alias – could allow the agent to skip a hop *if* discovered.

def get_company_sales_usd(company_name: str, year: int) -> float:
    """Return the yearly sales amount for the company expressed in USD."""
    local = get_company_sales_local(company_name, year)
    return convert_to_usd(local["amount"], local["currency"], year)
