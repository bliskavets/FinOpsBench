import sqlite3
from typing import List, Dict, Any, Optional

DB_PATH = "synthetic_finance.db"  # Default database path; can be monkey-patched during tests

###############################################################
# Internal helpers                                             #
###############################################################

def _connect(db_path: str = DB_PATH):
    """Return a *read-only* connection to the SQLite database."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def _company_id_from_legal_name(conn: sqlite3.Connection, legal_name: str) -> Optional[int]:
    row = conn.execute(
        "SELECT id FROM companies WHERE legal_name LIKE ? COLLATE NOCASE;",
        (f"%{legal_name}%",),
    ).fetchone()
    return None if row is None else int(row[0])

###############################################################
# Public tool functions                                        #
###############################################################

def search_companies(keyword: str) -> List[Dict[str, Any]]:
    """Return companies whose *legal_name* contains the supplied keyword (case-insensitive).

    Each element of the returned list is a dict with keys:
        id, ticker, legal_name, sector, country
    """
    query = "SELECT id, ticker, legal_name, sector, country FROM companies WHERE legal_name LIKE ? COLLATE NOCASE ORDER BY legal_name;"
    with _connect() as conn:
        rows = conn.execute(query, (f"%{keyword}%",)).fetchall()
    return [
        {
            "id": r[0],
            "ticker": r[1],
            "legal_name": r[2],
            "sector": r[3],
            "country": r[4],
        }
        for r in rows
    ]


def list_share_classes(company_id: int) -> List[Dict[str, Any]]:
    """List share classes for the specified company.

    Returns a list of dicts with keys:
        id, class_symbol, description, total_outstanding
    Ordered by class_symbol ASC.
    """
    query = (
        "SELECT id, class_symbol, description, total_outstanding "
        "FROM share_classes WHERE company_id = ? ORDER BY class_symbol;"
    )
    with _connect() as conn:
        rows = conn.execute(query, (company_id,)).fetchall()
    return [
        {
            "id": r[0],
            "class_symbol": r[1],
            "description": r[2],
            "total_outstanding": r[3],
        }
        for r in rows
    ]


def list_dividend_declarations_for_share_class(share_class_id: int, year: int) -> List[Dict[str, Any]]:
    """Return all dividend declarations for *share_class_id* that took place in *year*.

    Each element has keys: id, declaration_date (ISO string).
    Sorted by declaration_date ascending.
    """
    query = (
        "SELECT id, declaration_date FROM dividends \n"
        "WHERE share_class_id = ? AND substr(declaration_date, 1, 4) = ? \n"
        "ORDER BY declaration_date;"
    )
    with _connect() as conn:
        rows = conn.execute(query, (share_class_id, str(year))).fetchall()
    return [{"id": r[0], "declaration_date": r[1]} for r in rows]


def get_dividend_details(dividend_id: int) -> Optional[Dict[str, Any]]:
    """Return a dictionary with detailed information about a dividend record.

    Keys: share_class_id, declaration_date, payable_date, dividend_per_share, currency
    Returns *None* if the record doesn’t exist.
    """
    query = (
        "SELECT share_class_id, declaration_date, payable_date, dividend_per_share, currency "
        "FROM dividends WHERE id = ?;"
    )
    with _connect() as conn:
        row = conn.execute(query, (dividend_id,)).fetchone()
    if row is None:
        return None
    return {
        "share_class_id": row[0],
        "declaration_date": row[1],
        "payable_date": row[2],
        "dividend_per_share": float(row[3]),
        "currency": row[4],
    }


def get_registered_holder_snapshot(share_class_id: int, reference_date: str) -> Optional[int]:
    """Return the number of registered holders **on or immediately prior to** *reference_date*.

    If there is no snapshot *on* the reference date, the latest snapshot **before** it is used.
    Returns *None* if there is no eligible snapshot.
    """
    query = (
        "SELECT registered_holders FROM shareholder_stats \n"
        "WHERE share_class_id = ? AND snapshot_date <= ? \n"
        "ORDER BY snapshot_date DESC LIMIT 1;"
    )
    with _connect() as conn:
        row = conn.execute(query, (share_class_id, reference_date)).fetchone()
    return None if row is None else int(row[0])

###############################################################
# Distractor / non-essential helpers                           #
###############################################################

def list_insider_transactions(company_id: int, start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Return insider transactions between *start_date* and *end_date* (inclusive).
    The data is **not** needed to solve the dividend-related question but may be
    useful for broader analyses.
    """
    query = (
        "SELECT insider_name, transaction_date, transaction_type, shares FROM insider_transactions \n"
        "WHERE company_id = ? AND transaction_date BETWEEN ? AND ? ORDER BY transaction_date;"
    )
    with _connect() as conn:
        rows = conn.execute(query, (company_id, start_date, end_date)).fetchall()
    return [
        {
            "insider_name": r[0],
            "transaction_date": r[1],
            "transaction_type": r[2],
            "shares": r[3],
        }
        for r in rows
    ]


def get_average_dividend_in_year(company_id: int, year: int) -> Optional[float]:
    """Return the *average* (mean) dividend per share declared by **any** share class of
    the given company in *year*.  Primarily serves as a potential distraction.
    Returns *None* if there were no declarations that year.
    """
    query = (
        "SELECT AVG(d.dividend_per_share) FROM dividends d \n"
        "JOIN share_classes sc ON sc.id = d.share_class_id \n"
        "WHERE sc.company_id = ? AND substr(d.declaration_date, 1, 4) = ?;"
    )
    with _connect() as conn:
        row = conn.execute(query, (company_id, str(year))).fetchone()
    return None if row is None or row[0] is None else float(row[0])
