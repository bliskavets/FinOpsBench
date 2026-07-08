"""
tools_augmented.py
===================
A richer – and slightly more confusing – collection of helper tools that an
agent can call when reasoning about Entergy Louisiana’s financials.  All tools
are thin wrappers around the *augmented* SQLite database created by
`synthetic_db_generator_augmented.py`.  They purposefully expose data at
different granularities so that an agent must decide which path is the most
reliable to reach the answer.

Design goals
------------
1. Preserve *abstraction*: no direct SQL access for the agent.
2. Encourage multi-hop reasoning: the answer can be obtained by (at least)
   two separate sequences of tool calls, none of which is a single trivial
   hop.
3. Inject distractors: several tools return information that is not required
   for the current question yet looks plausible.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _connect():
    """Return a *read-only* connection to the SQLite database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 — Company search
# ---------------------------------------------------------------------------

def search_companies(keyword: str) -> List[str]:
    """Return a list of company names that contain the provided *keyword*.

    This is handy when the agent does not know the exact, full legal entity
    name stored in the DB.
    """
    keyword = f"%{keyword.strip()}%"
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies WHERE name LIKE ? ORDER BY name;", (keyword,))
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 2 — Enumerate available statement types for a given year & company
# ---------------------------------------------------------------------------

def list_financial_metrics(company_name: str, year: int) -> List[str]:
    """List all statement types (e.g. *net_revenue*, *ebitda*) that exist for
    the given *company* and *year*.
    """
    query = """
        SELECT st.name
          FROM financials AS f
          JOIN companies        AS c  USING (company_id)
          JOIN statement_types  AS st USING (type_id)
         WHERE c.name = ? AND f.year = ?
         ORDER BY st.name;
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name, year))
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOL 3 — Retrieve a concrete financial metric
# ---------------------------------------------------------------------------

def get_financial_metric(company_name: str, year: int, metric_name: str) -> float:
    """Return the *amount* (in millions of USD) for the requested metric.

    Parameters
    ----------
    company_name : str
        Exact legal name stored in the DB (agent can discover it through
        `search_companies`).
    year : int
        Fiscal year (e.g. 2008).
    metric_name : str
        One of the entries returned by `list_financial_metrics`, such as
        "net_revenue", "gross_revenue", etc.
    """
    query = """
        SELECT f.amount
          FROM financials AS f
          JOIN companies        AS c  USING (company_id)
          JOIN statement_types  AS st USING (type_id)
         WHERE c.name = ? AND f.year = ? AND st.name = ?;
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name, year, metric_name))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value found for {metric_name} – {company_name} – {year}."
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 4 — Variance components between two years
# ---------------------------------------------------------------------------

def get_revenue_change_components(
    company_name: str,
    base_year: int,
    target_year: int,
) -> List[Tuple[str, float]]:
    """Return granular *components* that explain the change in net revenue.

    The result is a list of tuples `(component_description, amount_in_millions)`
    where amounts are *signed* (+/-).  Components for other statement types or
    other companies/years are ignored.
    """
    query = """
        SELECT r.component, r.amount
          FROM revenue_change_components AS r
          JOIN companies AS c USING (company_id)
         WHERE c.name = ?
           AND r.base_year   = ?
           AND r.target_year = ?
         ORDER BY r.component;
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, (company_name, base_year, target_year))
        return [(row[0], float(row[1])) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Distractor tools – potential rabbit holes
# ---------------------------------------------------------------------------

def get_gross_revenue(company_name: str, year: int) -> float:
    """Return *gross revenue* (not needed for the current task, but tempting!)."""
    return get_financial_metric(company_name, year, "gross_revenue")


def get_random_peer_comparison(company_name: str) -> Dict[str, float]:
    """Return the latest-year *net revenue* numbers for a random peer group.

    Totally irrelevant to the question at hand, yet looks appealing.
    """
    # Pick a random year present for the target company, fetch same year for a
    # handful of other companies.
    import random

    with _connect() as conn:
        cur = conn.cursor()
        # Determine candidate years for the reference company
        cur.execute(
            """
            SELECT DISTINCT year
              FROM financials AS f JOIN companies AS c USING (company_id)
             WHERE c.name = ?
             ORDER BY year;
            """,
            (company_name,),
        )
        years = [row[0] for row in cur.fetchall()]
        if not years:
            return {}
        ref_year = random.choice(years)

        # Grab a few peer companies (excluding the target one)
        cur.execute("SELECT name FROM companies WHERE name <> ?;", (company_name,))
        peers = [row[0] for row in cur.fetchall()]
        random.shuffle(peers)
        peers = peers[:3]

        # Build the comparison dict
        comparison = {}
        for peer in peers:
            try:
                comparison[peer] = get_financial_metric(peer, ref_year, "net_revenue")
            except Exception:
                pass  # ignore missing data
        return comparison
