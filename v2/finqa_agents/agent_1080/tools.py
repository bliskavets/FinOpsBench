import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one(query: str, params: Optional[tuple] = None):
    """Utility helper to execute a read-only query and fetch a single value."""
    if params is None:
        params = tuple()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    conn.close()
    return result[0] if result else None


# -----------------------------------------------------------------------------
#                   Finance impairment investigation helper tools
# -----------------------------------------------------------------------------

def list_individual_brands() -> List[str]:
    """
    Return a list of brand names that carry individual (non-aggregated) impairment
    charges. The helper purposefully excludes the synthetic "total" row so that an
    agent must loop over individual brands to compute an aggregate on its own.

    Example result: ["progresso", "food should taste good", "mountain high"]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT brand FROM impairment_charges WHERE LOWER(brand) != 'total';")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_impairment_charge_for_brand(brand: str) -> float:
    """
    Given a brand name, return the impairment charge (in millions of USD) that was
    recorded for that brand.

    Parameters
    ----------
    brand : str
        The brand identifier (case-insensitive). Example: "progresso".

    Returns
    -------
    float
        The impairment charge amount. If no such brand exists, returns 0.0.
    """
    value = _fetch_one(
        "SELECT impairment_charge FROM impairment_charges WHERE LOWER(brand)=LOWER(?);",
        (brand,),
    )
    return float(value) if value is not None else 0.0


def get_reported_total_impairment() -> float:
    """
    Convenience tool that returns the total impairment charge as explicitly
    reported by management (i.e., the row labelled "total"). This can be used by
    an agent either as a direct answer or as a cross-check against a manually
    computed aggregate.
    """
    total = _fetch_one("SELECT impairment_charge FROM impairment_charges WHERE LOWER(brand) = 'total';")
    return float(total) if total is not None else 0.0