import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

###############################################################################
#                           Low-level DB helpers                              #
###############################################################################

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ensure_db_exists():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Synthetic finance DB not found. Make sure to run "
            "synthetic_db_generator_augmented.py first."
        )


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (immutable)."""
    _ensure_db_exists()
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)

###############################################################################
#                               AGENT TOOLS                                   #
###############################################################################
# Note: every public function below is intended to be exposed to the LLM agent
# via the smol-agents Tool abstraction.
###############################################################################


def list_all_contract_names() -> List[str]:
    """Return the names of every contract stored in the database."""
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT name FROM contracts ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_period_labels_for_contract(contract_name: str) -> List[str]:
    """List all period labels that have cost data for *contract_name*.

    Examples
    --------
    >>> get_period_labels_for_contract("Long-Term Transportation Agreement")
    ["2018", "2019", ..., "thereafter"]
    """
    sql = (
        "SELECT DISTINCT p.label "
        "FROM cost_components AS c "
        "JOIN contracts  AS k ON k.id = c.contract_id "
        "JOIN periods    AS p ON p.id = c.period_id "
        "WHERE k.name = ? "
        "ORDER BY p.id;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, (contract_name,))
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_cost_components(contract_name: str, period_label: str) -> List[Dict[str, int]]:
    """Return every cost component (type & amount in thousands) for the given
    (contract, period) pair.

    Returns
    -------
    list of dicts with keys ``component_type`` and ``amount_thousands``.
    If no data exist for that pair an empty list is returned (no exception).
    """
    sql = (
        "SELECT c.component_type, c.amount_thousands "
        "FROM cost_components AS c "
        "JOIN contracts AS k ON k.id = c.contract_id "
        "JOIN periods   AS p ON p.id = c.period_id "
        "WHERE k.name = ? AND p.label = ?;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, (contract_name, period_label))
        rows = cur.fetchall()
    return [
        {"component_type": row[0], "amount_thousands": row[1]} for row in rows
    ]


def convert_thousands_to_dollars(amount_in_thousands: int) -> int:
    """Utility helper – converts “in thousands” figures into plain dollars."""
    return amount_in_thousands * 1_000

###############################################################################
#                        SUPPLEMENTARY / DISTRACTOR TOOLS                    #
###############################################################################


def get_contract_overview(contract_name: str) -> Dict[str, int]:
    """Return a small overview with purely *meta* information.

    The overview contains the number of periods that have data for the contract
    and the total number of cost *components* stored.  It **does not** reveal
    the monetary totals directly (potential trap for lazy agents).
    """
    sql = (
        "SELECT COUNT(DISTINCT p.id) AS n_periods, COUNT(c.id) AS n_components "
        "FROM cost_components AS c "
        "JOIN contracts AS k ON k.id = c.contract_id "
        "JOIN periods   AS p ON p.id = c.period_id "
        "WHERE k.name = ?;"
    )
    with _get_ro_connection() as conn:
        cur = conn.execute(sql, (contract_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Contract '{contract_name}' not found.")
    return {"number_of_periods": row[0], "number_of_components": row[1]}


def list_all_component_types() -> List[str]:
    """Return every distinct component_type stored in the DB.

    This is mostly noise; an agent doesn’t need it to answer the main question
    but might be lured into exploring it nevertheless.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute("SELECT DISTINCT component_type FROM cost_components ORDER BY 1;")
        return [row[0] for row in cur.fetchall()]
