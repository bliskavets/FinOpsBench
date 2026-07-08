import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

##############################
# Internal helpers           #
##############################

def _ro_connection():
    """Open the SQLite DB in read-only mode so that tools cannot mutate data."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

##############################
#            TOOLS           #
##############################

def list_target_companies() -> List[str]:
    """Return alphabetically-sorted names of all target companies that appear in any acquisition."""
    query = """
        SELECT DISTINCT c.name
        FROM companies AS c
        JOIN acquisitions AS a ON a.target_company_id = c.id
        ORDER BY c.name;
    """
    with _ro_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_acquisition_codes_by_target(target_company_name: str) -> List[str]:
    """Given a target-company name (case-insensitive, substring allowed), return all matching acquisition codes."""
    query = """
        SELECT a.code
        FROM acquisitions AS a
        JOIN companies AS c ON c.id = a.target_company_id
        WHERE LOWER(c.name) LIKE '%' || LOWER(?) || '%'
        ORDER BY a.code;
    """
    with _ro_connection() as conn:
        rows = conn.execute(query, (target_company_name,)).fetchall()
    return [r[0] for r in rows]


def list_valuation_items(acquisition_code: str, category: Optional[str] = None) -> List[str]:
    """List all item names recorded for a given acquisition code. Optionally filter by the item category."""
    params = [acquisition_code]
    category_filter = ""
    if category is not None:
        category_filter = " AND vil.category = ?"
        params.append(category)

    query = f"""
        SELECT DISTINCT vil.item_name
        FROM acquisition_valuation_items AS avi
        JOIN valuation_items_lookup AS vil ON vil.id = avi.item_id
        JOIN acquisitions             AS a  ON a.id  = avi.acquisition_id
        WHERE a.code = ?{category_filter}
        ORDER BY vil.item_name;
    """
    with _ro_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [r[0] for r in rows]


def get_item_fair_value(acquisition_code: str, item_name: str) -> Optional[float]:
    """Return the recorded fair-value (in millions of USD) for a specific valuation item and acquisition code."""
    query = """
        SELECT avi.fair_value
        FROM acquisition_valuation_items AS avi
        JOIN valuation_items_lookup AS vil ON vil.id = avi.item_id
        JOIN acquisitions             AS a  ON a.id  = avi.acquisition_id
        WHERE a.code = ?
          AND LOWER(vil.item_name) = LOWER(?)
        LIMIT 1;
    """
    with _ro_connection() as conn:
        row = conn.execute(query, (acquisition_code, item_name)).fetchone()
    return None if row is None else float(row[0])


def convert_currency(amount: float, from_code: str, to_code: str) -> float:
    """Dummy currency-conversion helper.
    For the purpose of this synthetic setup, the only real conversion available
    is 1-to-1 so that USD amounts remain unchanged. The tool is included mainly
    as a potential distractor for the agent.
    """
    if from_code == to_code:
        return amount
    # Pretend we have some FX data: use fixed, clearly bogus rates
    fx = {
        ("USD", "EUR"): 0.9,
        ("EUR", "USD"): 1.11,
        ("USD", "GBP"): 0.78,
        ("GBP", "USD"): 1.28,
    }
    return amount * fx.get((from_code, to_code), 1.0)  # default factor 1.0 if unknown pair


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute `numerator / denominator * 100` and format as a percentage string."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is 0.")
    pct = round((numerator / denominator) * 100, decimals)
    return f"{pct}%"