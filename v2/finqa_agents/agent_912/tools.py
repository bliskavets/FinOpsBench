import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (internal-use only – **not** exposed as a tool)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()):
    """Helper that executes a read-only SELECT * query against the synthetic
    finance database and returns all rows.  It opens the connection in read-
    only mode and closes it immediately after fetching the data to keep the
    public tool functions very small and deterministic.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH.resolve()} – make sure you ran the "
            f"synthetic_db_generator script before calling the tools."
        )

    #     open the DB in immutable mode (URI) to ensure it is read-only
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions – **these are the only callables the agent sees**
# ---------------------------------------------------------------------------

def list_unrecognized_tax_benefit_snapshots():
    """Return a list of dictionaries – one per snapshot balance that is stored
    for gross unrecognized tax benefits.  Each dictionary contains:
        • period      – ISO date string (YYYY-MM-DD)
        • description – textual label of the line item in the note
    The caller can subsequently use `get_snapshot_amount(description)` to
    obtain the numeric amount for a specific description.
    """
    rows = _fetchall(
        "SELECT period, description FROM unrecognized_tax_benefit_balances ORDER BY period"
    )
    return [
        {"period": period, "description": description}
        for (period, description) in rows
    ]


def get_snapshot_amount(description: str):
    """Given an *exact* description string (case insensitive match) that
    identifies a balance snapshot (e.g. "balance at september 30 2011"),
    return the corresponding amount as an **integer** that represents the
    value in thousands of U.S. dollars.
    Raises ValueError if the description is not found or not unique.
    """
    rows = _fetchall(
        "SELECT amount FROM unrecognized_tax_benefit_balances WHERE lower(description)=lower(?)",
        (description,),
    )
    if not rows:
        raise ValueError(f"No snapshot found for description: {description!r}")
    if len(rows) > 1:
        raise ValueError(
            f"Multiple snapshots matched description {description!r}; provide a more specific label."
        )
    return rows[0][0]  # integer (thousands USD)


def compute_percentage_change(old_amount: int, new_amount: int, rounding: str = "nearest"):
    """Compute the percentage change from *old_amount* to *new_amount*.

    Parameters
    ----------
    old_amount & new_amount : int
        Amounts expressed in the same unit (here, thousands of USD).
    rounding : str, optional
        - "nearest" (default): round to the nearest whole number using the
          accounting-friendly HALF-UP rule.
        - "floor":   always round down (toward negative infinity).
        - "ceiling": always round up  (toward positive infinity).

    Returns
    -------
    str
        The percentage change rendered as a string with a trailing percent
        sign, e.g. "63%".
    """
    if old_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0.")

    change = Decimal(new_amount - old_amount) / Decimal(old_amount) * Decimal(100)

    if rounding == "nearest":
        quantised = change.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    elif rounding == "floor":
        quantised = change.quantize(Decimal("1"), rounding="ROUND_FLOOR")
    elif rounding == "ceiling":
        quantised = change.quantize(Decimal("1"), rounding="ROUND_CEILING")
    else:
        raise ValueError(
            "Invalid rounding mode. Choose among: 'nearest', 'floor', 'ceiling'."
        )

    return f"{int(quantised)}%"