"""tools_augmented.py
Augmented toolset built on top of the relational database created by
`synthetic_db_generator_augmented.py`.  
The tools are the *only* interface an agent will have to query the data –
raw SQL access is not exposed.

The design goal is to expose the information required to answer the
question in several hops while also providing many irrelevant or only
partially-useful helpers that may distract a sub-optimal agent.
"""
from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

######################################################################
# Internal helpers (NOT exposed as public tools)
######################################################################

@lru_cache(maxsize=None)
def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a cached connection to the SQLite database."""
    return sqlite3.connect(db_path)


def _fetchall(query: str, params: Tuple, db_path: str = DB_PATH):
    con = _get_connection(db_path)
    cur = con.cursor()
    cur.execute(query, params)
    return cur.fetchall()


def _fetchone(query: str, params: Tuple, db_path: str = DB_PATH):
    con = _get_connection(db_path)
    cur = con.cursor()
    cur.execute(query, params)
    return cur.fetchone()

######################################################################
# Public tools
######################################################################

def list_companies(db_path: str = DB_PATH) -> List[str]:
    """Return all company names present in the database."""
    rows = _fetchall("SELECT name FROM companies ORDER BY name", tuple(), db_path)
    return [r[0] for r in rows]


def get_company_id(company_name: str, db_path: str = DB_PATH) -> Optional[int]:
    """Return the internal ID of the company (or None if not found)."""
    row = _fetchone(
        "SELECT id FROM companies WHERE lower(name) = lower(?)", (company_name,), db_path
    )
    return None if row is None else row[0]


def list_filings_for_company(company_name: str, db_path: str = DB_PATH) -> List[int]:
    """Return all filing years on record for a given company (sorted ascending)."""
    cid = get_company_id(company_name, db_path)
    if cid is None:
        return []
    rows = _fetchall(
        "SELECT filing_year FROM rate_filings WHERE company_id = ? ORDER BY filing_year",
        (cid,),
        db_path,
    )
    return [r[0] for r in rows]


def _get_metric_amount(company: str, year: int, metric_name: str, db_path: str = DB_PATH) -> Optional[float]:
    query = """
        SELECT m.amount_dollars
        FROM metrics m
        JOIN rate_filings f ON m.filing_id = f.id
        JOIN companies c ON c.id = f.company_id
        WHERE lower(c.name) = lower(?) AND f.filing_year = ? AND m.metric_name = ?
    """
    row = _fetchone(query, (company, year, metric_name), db_path)
    return None if row is None else row[0]

# -------------------------------------------------------------------
# Target-useful tools (multi-hop)
# -------------------------------------------------------------------

def get_requested_retail_rate_increase_dollars(company: str, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return the requested retail rate increase for a filing (raw dollars)."""
    return _get_metric_amount(company, year, "requested_retail_rate_increase", db_path)


def get_net_revenue_increase_dollars(company: str, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return the net revenue increase for a filing (raw dollars)."""
    return _get_metric_amount(company, year, "net_revenue_increase", db_path)


def dollars_to_millions(amount_dollars: float) -> float:
    """Simple unit-conversion helper."""
    return amount_dollars / 1_000_000.0

# -------------------------------------------------------------------
# Distraction / supplemental tools
# -------------------------------------------------------------------

def get_operating_margin(company: str, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return the operating margin for a filing (ratio, 0-1)."""
    return _get_metric_amount(company, year, "operating_margin", db_path)


def list_metrics_for_filing(company: str, year: int, db_path: str = DB_PATH) -> List[str]:
    """Return the metric names that exist for a given company/year filing."""
    query = """
        SELECT m.metric_name
        FROM metrics m
        JOIN rate_filings f ON m.filing_id = f.id
        JOIN companies c ON c.id = f.company_id
        WHERE lower(c.name) = lower(?) AND f.filing_year = ?
    """
    rows = _fetchall(query, (company, year), db_path)
    return [r[0] for r in rows]


def get_metric_amount_dollars(company: str, year: int, metric_name: str, db_path: str = DB_PATH) -> Optional[float]:
    """Generic accessor to retrieve *any* metric amount in dollars."""
    return _get_metric_amount(company, year, metric_name, db_path)
