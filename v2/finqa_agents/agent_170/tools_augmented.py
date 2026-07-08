import sqlite3
from pathlib import Path
from typing import List, Optional, Union

"""
A richer collection of *tools* that sit on top of the augmented database created
by `synthetic_db_generator_augmented.py`.

The guiding idea is to force an agent to take **multiple hops**:
    1. Identify the country code that corresponds to the textual country name
       mentioned in the scenario ("Germany").
    2. Discover which pension plan(s) belong to that country.
    3. Obtain the 2015 figures for ABO and PBO of the *German* plan.
    4. Compute the requested difference.

None of the helpers below expose raw SQL – they are abstractions with
well-defined semantics that can be called by an LLM-agent.
"""

###############################################################################
# Configuration & low-level helpers                                           #
###############################################################################

_DB_DEFAULT_PATH = Path("synthetic_finance.db")


def _connect(db_path: Optional[Path] = None):
    """Open a *read-only* SQLite connection (helper, **not** a public tool)."""
    path = Path(db_path or _DB_DEFAULT_PATH)
    if not path.exists():
        raise FileNotFoundError(f"SQLite database not found at {path}")

    # `uri=True` + immutable=1 guarantees read-only mode (no locking issues)
    return sqlite3.connect(f"file:{path.as_posix()}?immutable=1", uri=True)


###############################################################################
# Public tools                                                                #
###############################################################################


def get_country_code(country_name: str) -> str:
    """Return the ISO-style *country code* that corresponds to *country_name*.

    Example:
    >>> get_country_code("Germany")
    'DE'
    """
    cn = country_name.strip().lower()
    with _connect() as conn:
        cur = conn.execute(
            "SELECT country_code FROM countries WHERE lower(name) = ?;", (cn,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown country: {country_name}")
    return row[0]


def list_pension_plans(country_code: str) -> List[str]:
    """List *all* pension plan names registered for the given *country_code*."""
    with _connect() as conn:
        cur = conn.execute(
            "SELECT plan_name FROM plans WHERE country_code = ? ORDER BY plan_id;",
            (country_code,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_obligation_amount(
    plan_name: str, obligation_code: str, year: int
) -> int:
    """Retrieve the obligation amount (in USD millions).

    Parameters
    ----------
    plan_name : str
        Human-readable plan identifier, e.g. "German Pension Plan".
    obligation_code : str
        Either "ABO", "PBO" or another code present in the DB.
    year : int
        Calendar year (e.g. 2015).
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT m.amount_million
            FROM   measurements   AS m
                   JOIN plans     AS p ON p.plan_id  = m.plan_id
                   JOIN obligation_types o ON o.type_id = m.type_id
            WHERE  lower(p.plan_name)    = ?
              AND  o.code                = ?
              AND  m.year                = ?;
            """,
            (plan_name.strip().lower(), obligation_code, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No measurement for plan='{plan_name}', code='{obligation_code}', year={year}"
        )
    return int(row[0])


def compute_difference(amount_a: Union[int, float], amount_b: Union[int, float]) -> float:
    """Return *amount_a − amount_b* (simple arithmetic helper)."""
    return amount_a - amount_b

###############################################################################
# Optional distraction / decoy tools                                         #
###############################################################################


def list_obligation_types() -> List[str]:
    """Return a list of all obligation *codes* present in the database.

    This tool is **not** required to solve the task but may attract an
    unprincipled agent into unnecessary exploration.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT code FROM obligation_types ORDER BY code;")
        return [r[0] for r in cur.fetchall()]