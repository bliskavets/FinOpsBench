import sqlite3
from pathlib import Path
from typing import List, Dict

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_oci_items_for_year(year: int) -> List[Dict]:
    """Return all OCI roll-forward line items for the given year.

    Each element of the returned list is a dictionary with keys:
        activity            – textual description of the line item
        amount_before_tax   – integer amount in millions (before tax)
        remains_in_equity   – 1 if the item still sits in AOCI at year-end, 0 otherwise

    Example return value for 2001 (ordering may differ):
        [
            {
                'activity': 'change in fair value',
                'amount_before_tax': 4,
                'remains_in_equity': 1
            },
            {
                'activity': 'reclassification to earnings',
                'amount_before_tax': -32,
                'remains_in_equity': 0
            }
        ]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT activity, amount_before_tax, remains_in_equity
          FROM oci_activities
         WHERE year = ?;
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()

    # Convert to list[dict] for easier downstream use by an LLM agent.
    return [
        {
            "activity": r[0],
            "amount_before_tax": r[1],
            "remains_in_equity": r[2],
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_statutory_tax_rate(year: int) -> float:
    """Return the blended statutory tax rate (as a decimal) applicable to the given year.

    Example: 0.50 for 50 %.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT rate FROM tax_rates WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Tax rate for year {year} not found in database.")
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 3 (helper, non-DB)
# ---------------------------------------------------------------------------

def convert_before_tax_to_net(amount_before_tax: int, tax_rate: float) -> int:
    """Convert a before-tax OCI amount (in millions) to its net-of-tax value.

    The conversion uses the supplied *tax_rate* (decimal).  The function rounds
    to the nearest integer because the synthetic data in this environment is in
    whole millions.
    """
    net_amount = round(amount_before_tax * (1 - tax_rate))
    return int(net_amount)
