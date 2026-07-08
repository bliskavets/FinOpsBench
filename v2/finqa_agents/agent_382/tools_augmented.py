import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

"""
A richer set of tools that sit on top of the augmented synthetic_finance.db.
The functions expose exactly the information an agent might need – and some
extra, potentially distracting, information.

Every tool includes a concise doc-string so that an LLM can inspect their
behaviour when it reasons which tool to call next.

IMPORTANT:  None of the tools give direct SQL access.  They only expose
high-level, business-friendly abstractions.
"""

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed to the agent
# ---------------------------------------------------------------------------

def _ro_conn():
    """Return a read-only sqlite3 connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOLS (visible to the language-model agent)
# ---------------------------------------------------------------------------

def list_acquisition_asset_allocations(acquisition_name: str) -> List[Dict]:
    """Return detailed asset allocations for a given acquisition.

    Parameters
    ----------
    acquisition_name : str
        Exact (case-insensitive) name of the acquisition.

    Returns
    -------
    List[Dict]
        Each element is a dictionary with keys:
        - category  : asset category name (str)
        - amount    : numeric amount expressed in *the original currency* (float)
        - currency  : ISO currency code of that amount (str)

    Note: amounts might be expressed in multiple currencies; use
    `get_currency_to_usd_rate` to convert to USD.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ac.name   AS category,
                   aaa.amount AS amount,
                   cur.code   AS currency
            FROM acquisitions a
            JOIN acquisition_asset_allocations aaa ON aaa.acquisition_id = a.id
            JOIN asset_categories ac              ON ac.id = aaa.asset_category_id
            JOIN currencies cur                   ON cur.id = aaa.currency_id
            WHERE lower(a.name) = lower(?)
            ORDER BY ac.name;
            """,
            (acquisition_name,),
        )
        rows = cur.fetchall()
    return [
        {"category": cat, "amount": float(amt), "currency": ccy} for cat, amt, ccy in rows
    ]


def get_acquisition_jurisdiction(acquisition_name: str) -> str:
    """Return the jurisdiction (country) tied to an acquisition."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT j.name
            FROM acquisitions a
            JOIN jurisdictions j ON j.id = a.jurisdiction_id
            WHERE lower(a.name) = lower(?)
            LIMIT 1;
            """,
            (acquisition_name,),
        )
        row = cur.fetchone()
    return row[0] if row else ""


def is_asset_category_deductible_in_jurisdiction(category_name: str, jurisdiction_name: str) -> bool:
    """Return True/False depending on tax deductibility rules.

    Looks up the `tax_rules` table.  If no explicit rule exists the function
    returns False.
    """
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT deductible
            FROM tax_rules tr
            JOIN asset_categories ac ON ac.id = tr.asset_category_id
            JOIN jurisdictions j     ON j.id  = tr.jurisdiction_id
            WHERE lower(ac.name) = lower(?) AND lower(j.name) = lower(?)
            LIMIT 1;
            """,
            (category_name, jurisdiction_name),
        )
        row = cur.fetchone()
    return bool(row[0]) if row else False


def get_currency_to_usd_rate(currency_code: str) -> float:
    """Return the FX rate to convert the given currency into USD."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT to_usd_rate FROM currencies WHERE upper(code) = upper(?) LIMIT 1;""",
            (currency_code,),
        )
        row = cur.fetchone()
    return float(row[0]) if row else 0.0


# ---------------------------------------------------------------------------
# Bonus / distracting tools – may not be relevant to every task
# ---------------------------------------------------------------------------

def list_company_segments_for_acquisition(acquisition_name: str) -> List[str]:
    """Return all company segments associated with an acquisition (noise tool)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cs.segment_name
            FROM acquisitions a
            JOIN acquisitions_segments asg ON asg.acquisition_id = a.id
            JOIN company_segments cs       ON cs.id = asg.segment_id
            WHERE lower(a.name) = lower(?);
            """,
            (acquisition_name,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def list_all_acquisitions() -> List[str]:
    """Return names of all acquisitions contained in the database (noise tool)."""
    with _ro_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM acquisitions ORDER BY acquisition_date;")
        rows = cur.fetchall()
    return [r[0] for r in rows]
