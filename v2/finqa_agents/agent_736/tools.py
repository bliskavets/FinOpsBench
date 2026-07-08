import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"


def _fetch_items(year: int, keyword: str) -> Dict[str, int]:
    """Internal helper that returns a mapping {item: amount} for rows whose *item*
    contains the supplied keyword (case-insensitive).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT item, amount_millions
        FROM balance_sheet
        WHERE year = ? AND lower(item) LIKE '%' || lower(?) || '%';
        """,
        (year, keyword),
    )
    results = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return results


def get_asset_items_for_year(year: int) -> Dict[str, int]:
    """Return all balance-sheet *asset* items for the requested year as a
    mapping {item_name : amount_in_millions}.  Only rows whose *item* field
    contains the word "asset" (case-insensitive) are included.
    """
    return _fetch_items(year, "asset")


def get_liability_items_for_year(year: int) -> Dict[str, int]:
    """Return all balance-sheet *liability* items for the requested year as a
    mapping {item_name : amount_in_millions}.  Only rows whose *item* field
    contains the word "liabilit" (case-insensitive) are included.
    """
    return _fetch_items(year, "liabilit")


def get_definition_of_working_capital() -> str:
    """Provide the textbook definition of working capital to guide calculations.

    Although the definition is static text, exposing it as a tool keeps all
    domain knowledge accessible via tool calls rather than hard-coding it in
    an agent's prompt.
    """
    return (
        "Working capital is defined as Current Assets minus Current Liabilities. "
        "It measures a company's short-term liquidity position."
    )