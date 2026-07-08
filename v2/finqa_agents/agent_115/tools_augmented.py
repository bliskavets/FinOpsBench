import sqlite3
from typing import List, Tuple

# Path to augmented synthetic database (created by synthetic_db_generator_augmented.py)
DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper – open DB read-only (fallback to r/w if SQLite version old)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection to the finance DB in *read-only* mode when possible."""
    try:
        # URI makes connection immutable (read-only) on SQLite ≥ 3.32
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        # Fallback for older SQLite versions shipped with some Python distros.
        return sqlite3.connect(DB_PATH)


# =============================  PUBLIC TOOLS  ============================= #
# NOTE: Each function below is meant to be callable by an agentic model.     #
# They deliberately expose *partial* snippets of information such that the   #
# agent must chain several tools together to derive the final answer.        #
# ======================================================================== #


def list_modification_categories() -> List[Tuple[int, str]]:
    """Return all modification categories recorded in the system.

    Each tuple in the returned list is (mod_id, description).
    The agent can use this to discover which *mod_id* corresponds to the
    scenario it is investigating. Descriptions may contain overlapping
    wording, so careful selection is needed.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT mod_id, description FROM modifications ORDER BY mod_id;")
        return [(int(row[0]), str(row[1])) for row in cur.fetchall()]


def find_modification_ids_by_phrase(phrase: str) -> List[int]:
    """Search modification categories whose *description* contains *phrase* (case-insensitive).

    Parameters
    ----------
    phrase : str
        A keyword or phrase to search for.

    Returns
    -------
    List[int]
        List of *mod_id* values whose description matches the phrase.
        Empty list if no match is found.
    """
    phrase_like = f"%{phrase.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mod_id
            FROM   modifications
            WHERE  lower(description) LIKE ?
            ORDER BY mod_id;
            """,
            (phrase_like,),
        )
        return [int(r[0]) for r in cur.fetchall()]


def get_modification_charge(mod_id: int, fiscal_year: int) -> float:
    """Retrieve the recognised charge (in millions of USD) for a given modification and year.

    Parameters
    ----------
    mod_id : int
        Identifier of the modification category (obtainable via other tools).
    fiscal_year : int
        Year for which the charge amount is requested.

    Returns
    -------
    float
        Charge amount in millions of USD.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM   modification_charges
            WHERE  mod_id = ? AND fiscal_year = ? AND currency = 'USD';
            """,
            (mod_id, fiscal_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No charge found for mod_id={mod_id} in {fiscal_year}.")
        return float(row[0])


def compute_ratio(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* rounded to two decimals.

    Provided as a convenience so the agent does not need to implement maths
    in-prompt. Will raise ZeroDivisionError if *denominator* is zero.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator provided to compute_ratio is zero.")
    return round(numerator / denominator, 2)


# ------------------------- Distractor / Noise tools ------------------------ #


def get_misc_expense(department: str, year: int) -> float:
    """Return the amount (in millions) of miscellaneous expense for a department.

    This tool has *no relevance* to the primary question but is provided to
    increase the action space and potential for confusion.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_million
            FROM   misc_expenses
            WHERE  department = ? AND fiscal_year = ?;
            """,
            (department, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("No such expense item found.")
        return float(row[0])