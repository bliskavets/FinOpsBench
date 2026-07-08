import sqlite3
from typing import List, Dict, Tuple, Optional

"""
Extended set of helper tools that sit **on top** of the augmented synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

The idea behind this larger toolbox is to expose fairly high-level, business
semantics so that an autonomous agent must chain two-plus calls in order to
answer the prompt ("What portion of the total purchase consideration is
goodwill?").  A few distracting / decoy helpers are also included – their
contract is correct, but they return information that is *irrelevant* for the
final computation and may therefore mislead a shallow agent.
"""

DB_PATH = "synthetic_finance.db"  # single source of truth for the SQLite file

###############################################################################
# INTERNAL LOW-LEVEL HELPERS (not exposed to the agent)
###############################################################################

def _query_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run a SELECT that is expected to return **at most** one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _query_all(query: str, params: Tuple = tuple()) -> List[sqlite3.Row]:
    """Run a SELECT that can return multiple rows, using Row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# HIGH-LEVEL TOOLS (exposed to the agent)
###############################################################################

def list_all_acquisition_codes() -> List[str]:
    """
    Return a list with the *public* codes of every acquisition stored in the
    database (e.g., "FIS_GAMING", "XYZ_PAY", …).  Useful as a discovery step
    when the agent does not know the exact internal identifier.
    """
    rows = _query_all("SELECT acquisition_code FROM acquisitions ORDER BY acquisition_code", ())
    return [r["acquisition_code"] for r in rows]


def describe_acquisition(acquisition_code: str) -> Dict[str, str]:
    """
    Get a short fact-sheet describing an acquisition: internal numeric id,
    human description and closing date.  Handy when the agent wants to confirm
    it selected the proper target before drilling into component details.
    """
    row = _query_one(
        """
        SELECT acquisition_id, description, acquisition_date
        FROM acquisitions
        WHERE acquisition_code = ?
        """,
        (acquisition_code,),
    )
    if row is None:
        raise ValueError(f"Acquisition code '{acquisition_code}' does not exist.")
    acq_id, desc, acq_date = row
    return {
        "acquisition_id": int(acq_id),
        "description": desc,
        "acquisition_date": acq_date,
    }


def list_components(acquisition_code: str) -> List[Dict[str, float]]:
    """
    Return every component line (name + amount in thousands) for the specified
    *acquisition_code*.
    """
    rows = _query_all(
        """
        SELECT component_name, amount
        FROM acquisition_components AS ac
        JOIN acquisitions          AS a USING (acquisition_id)
        WHERE a.acquisition_code = ?
        ORDER BY component_name
        """,
        (acquisition_code,),
    )
    return [{"component_name": r["component_name"], "amount": float(r["amount"])} for r in rows]


def get_component_amount(acquisition_code: str, component_name: str) -> float:
    """
    Fetch the monetary amount (in **thousands of USD**) associated with
    *component_name* for the referenced acquisition.  Case-insensitive on the
    component name.
    """
    row = _query_one(
        """
        SELECT ac.amount
        FROM acquisition_components ac
        JOIN acquisitions a USING (acquisition_id)
        WHERE a.acquisition_code = ? AND LOWER(ac.component_name) = LOWER(?)
        """,
        (acquisition_code, component_name),
    )
    if row is None:
        raise ValueError(
            f"Component '{component_name}' not found for acquisition '{acquisition_code}'."
        )
    return float(row[0])


def get_amount_of_goodwill(acquisition_code: str) -> float:
    """
    Convenience wrapper that directly returns the *goodwill* amount for the
    specified acquisition.
    """
    return get_component_amount(acquisition_code, "goodwill")


def get_total_purchase_consideration(acquisition_code: str) -> float:
    """Return the *total purchase consideration* line for the acquisition."""
    return get_component_amount(acquisition_code, "total_purchase_consideration")


# ---------------------------------------------------------------------------
# Calculations / light business logic helpers
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Compute the ratio *numerator / denominator* expressed as a percentage
    string with the specified precision. Example: `calculate_percentage(2, 5)`
    -> "40.0%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot calculate percentage.")
    pct = (numerator / denominator) * 100
    return f"{pct:.{decimals}f}%"


# ---------------------------------------------------------------------------
# **Noisy / potentially misleading helpers** (still accurate!)
# ---------------------------------------------------------------------------

def get_component_category(component_name: str) -> str:
    """
    Return the accounting category label (e.g., "intangible", "liability") for
    a component.  This information is *not* necessary to solve the main task,
    but an agent might erroneously believe it needs to classify components
    before proceeding.
    """
    row = _query_one(
        "SELECT category_label FROM component_categories WHERE component_name = ?",
        (component_name,),
    )
    if row is None:
        raise ValueError(f"Unknown component name '{component_name}'.")
    return row[0]


def list_components_by_category(acquisition_code: str, category_label: str) -> List[str]:
    """
    Return the *names* of every component of the given acquisition that belong
    to the requested `category_label`.  Another potential distraction, since
    filtering by category is unnecessary for the ratio computation.
    """
    rows = _query_all(
        """
        SELECT ac.component_name
        FROM acquisition_components ac
        JOIN acquisitions a           USING (acquisition_id)
        JOIN component_categories cc  ON cc.component_name = ac.component_name
        WHERE a.acquisition_code = ? AND cc.category_label = ?
        """,
        (acquisition_code, category_label),
    )
    return [r["component_name"] for r in rows]
