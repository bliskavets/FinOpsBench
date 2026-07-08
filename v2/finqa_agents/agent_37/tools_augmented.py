"""tools_augmented.py
A richer tool-kit built on top of the augmented database produced by
`synthetic_db_generator_augmented.py`.  The tools purposely expose only *task
relevant* abstractions – no raw SQL – so an LLM agent must compose several of
these utilities to arrive at the correct answer.

The design philosophy is to:
1. Split the journey into multiple hops (company lookup ➜ line-item discovery
   ➜ numeric retrieval ➜ arithmetic), and
2. Provide additional, seemingly-useful tools that are actually *irrelevant* to
   the benchmark question, thereby increasing the decision-making complexity.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from random import choice, randint
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Constants & helpers
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")  # expected location (created beforehand)


def _get_conn() -> sqlite3.Connection:
    """Return a *new* read-only connection to the SQLite DB (thread safe)."""
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# Dimension-level discovery tools
# ---------------------------------------------------------------------------

def search_companies(keyword: str) -> List[str]:
    """Return *company names* that contain the case-insensitive `keyword`.

    Example
    -------
    >>> search_companies("fidelity")
    ["Fidelity National Information Services, Inc."]
    """
    pattern = f"%{keyword.lower()}%"
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies WHERE lower(name) LIKE ? ORDER BY name", (pattern,))
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> Optional[int]:
    """Translate a human-readable `company_name` into its internal surrogate key.
    Returns `None` if no exact match exists.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Line-item discovery tools
# ---------------------------------------------------------------------------

def list_all_line_item_codes() -> List[str]:
    """Return **all** line-item machine codes present in the DB (alphabetical order)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM line_items ORDER BY code")
        return [r[0] for r in cur.fetchall()]


def find_line_item_codes_by_keywords(keywords: List[str]) -> List[str]:
    """Return codes whose *description* OR *code* contains **all** `keywords`.

    The lookup is case-insensitive and ignores underscores.
    """
    norm_keywords = [k.lower().replace("_", " ").strip() for k in keywords]
    with _get_conn() as conn:
        cur = conn.cursor()
        # Fetch candidates once, iterate in Python for flexible matching.
        cur.execute("SELECT code, description FROM line_items")
        hits: List[str] = []
        for code, desc in cur.fetchall():
            haystack = f"{code} {desc}".lower().replace("_", " ")
            if all(kw in haystack for kw in norm_keywords):
                hits.append(code)
        return hits


# ---------------------------------------------------------------------------
# Fact-level data retrieval tools
# ---------------------------------------------------------------------------

def get_financial_amount(company_id: int, line_item_code: str, year: int) -> Optional[float]:
    """Return the `amount_mn_usd` for the triple (company, line_item, year).

    Returns `None` if the record is absent.  Amounts are expressed *in millions
    of USD* as stored in the DB.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT f.amount_mn_usd
            FROM financials AS f
            JOIN companies   AS c ON c.id = f.company_id
            JOIN line_items  AS l ON l.id = f.line_item_id
            WHERE f.company_id = ? AND l.code = ? AND f.year = ?
            """,
            (company_id, line_item_code, year),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Arithmetic helpers
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Return (new − old) / old × 100 . Raises if `old_value` is zero."""
    if old_value == 0:
        raise ValueError("old_value is zero – percentage change undefined")
    return (new_value - old_value) / old_value * 100.0


def format_as_whole_percent(value: float) -> str:
    """Round `value` to the nearest integer and append a '%' sign."""
    return f"{int(round(value))}%"


# ---------------------------------------------------------------------------
# *Distractor* / "decoy" tools (not required for the benchmark answer)
# ---------------------------------------------------------------------------

def get_total_assets(company_name: str, year: int) -> Optional[float]:
    """Return *Total Assets* amount for the specified company & year or `None`."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT f.amount_mn_usd
            FROM financials AS f
            JOIN companies  AS c ON c.id = f.company_id
            JOIN line_items AS l ON l.id = f.line_item_id
            WHERE c.name = ? AND l.code = 'total_assets' AND f.year = ?
            """,
            (company_name, year),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def random_financial_trivia() -> str:
    """Return a random, utterly useless piece of trivia from the DB."""
    with _get_conn() as conn:
        cur = conn.cursor()
        # pick a random record's description and year just for fun
        cur.execute("SELECT description FROM line_items")
        desc = choice(cur.fetchall())[0]
        year = randint(2010, 2020)
    return f"Did you know? Back in {year}, many companies reported '{desc}'! (Completely irrelevant here.)"
