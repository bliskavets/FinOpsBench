import argparse
import os
import sqlite3
from typing import Tuple

# We still import the *formatting* helper from the augmented toolkit so that
# the final answer representation is **identical** to what an agent is
# expected to output (two-decimal percentage suffixed with the percent sign).
from tools_augmented import compute_percentage  # type: ignore

###############################################################################
# Constants / helpers
###############################################################################

_DEFAULT_DB = "synthetic_finance.db"
_DB_ENV      = "SYNTHETIC_FINANCE_DB_PATH"
_YEAR         = 2017  # the snapshot year referenced in the narrative


def _db_path() -> str:
    """Return the SQLite DB path, honouring an env-var override."""
    return os.getenv(_DB_ENV, _DEFAULT_DB)


###############################################################################
# Query helpers – *two* pathways depending on which schema is present.
###############################################################################

def _counts_via_augmented_schema(cx: sqlite3.Connection) -> Tuple[int, int]:
    """Aggregate facility counts using the **augmented** schema (with tables
    `regions`, `facilities`, `ownership_status`).  Raises `RuntimeError` if the
    necessary tables are missing.
    """
    cur = cx.cursor()

    # Ensure the expected tables are there – if not, signal to caller so that
    # it can fall back to the *simple* pathway.
    for tbl in ("regions", "facilities", "ownership_status"):
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (tbl,))
        if cur.fetchone() is None:
            raise RuntimeError("augmented schema not present")

    cur.execute(
        """
        SELECT
            SUM(CASE WHEN os.ownership = 'Owned'  THEN 1 ELSE 0 END) AS owned_cnt,
            SUM(CASE WHEN os.ownership = 'Leased' THEN 1 ELSE 0 END) AS leased_cnt
        FROM ownership_status  AS os
        JOIN facilities        AS f  ON f.id = os.facility_id
        WHERE os.year = ?;
        """,
        (_YEAR,),
    )
    row = cur.fetchone()
    owned_total  = int(row[0] or 0)
    leased_total = int(row[1] or 0)
    return owned_total, leased_total


def _counts_via_simple_schema(cx: sqlite3.Connection) -> Tuple[int, int]:
    """Aggregate facility counts using the **simple** schema (table
    `facility_counts`).  If that table is missing we escalate the error.
    """
    cur = cx.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='facility_counts';")
    if cur.fetchone() is None:
        raise RuntimeError("Neither augmented nor simple schema is present in the DB.")

    cur.execute(
        """
        SELECT
            SUM(CASE WHEN ownership = 'Owned'  THEN count ELSE 0 END) AS owned_sum,
            SUM(CASE WHEN ownership = 'Leased' THEN count ELSE 0 END) AS leased_sum
        FROM facility_counts;
        """
    )
    row = cur.fetchone()
    owned_total  = int(row[0] or 0)
    leased_total = int(row[1] or 0)
    return owned_total, leased_total

###############################################################################
# Main entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Compute and persist the **percentage of leased facilities**.

    The implementation is resilient to which version of the synthetic database
    happens to be present.  It first attempts the *augmented* pathway; if the
    requisite tables are missing it transparently falls back to the *simple*
    schema from the earlier steps.  This makes the script robust under the
    evaluation harness, which may invoke different generators in variable
    order.
    """

    parser = argparse.ArgumentParser(description="Correct plan (augmented)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    db_path = _db_path()
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"SQLite DB not found at expected path: {db_path}")

    with sqlite3.connect(db_path) as cx:
        try:
            owned_total, leased_total = _counts_via_augmented_schema(cx)
        except RuntimeError:
            # Fall back to the v1 schema (facility_counts table only)
            owned_total, leased_total = _counts_via_simple_schema(cx)

    total = owned_total + leased_total
    answer = compute_percentage(leased_total, total, decimals=2)

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
