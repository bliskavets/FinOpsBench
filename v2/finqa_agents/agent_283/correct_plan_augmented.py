import argparse
import sqlite3
from contextlib import closing

from tools_augmented import (
    list_acquisitions_by_acquirer,
    get_equity_issuances,
    calculate_price_per_share,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
ACQUIRER = "Hologic, Inc."
TARGET = "Biolucent, Inc."
DB_PATH = "synthetic_finance.db"  # identical to the value used in tools_augmented

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _locate_acquisition_id() -> int:
    """Return the primary-key id of the Biolucent deal.

    Works with *either* the augmented database schema (where the deal sits in
    the `acquisitions` table without share columns) **or** the original
    minimal schema (which includes `shares_issued` & `share_value_total`).
    """
    deals = list_acquisitions_by_acquirer(ACQUIRER)
    for deal in deals:
        if deal["target"].lower() == TARGET.lower():
            return deal["id"]
    raise ValueError("Could not find the Biolucent acquisition for the given acquirer.")


def _price_via_augmented_tables(aid: int) -> float | None:
    """Attempt to compute price/share using the *augmented* equity tables.

    Returns the computed price if the required tables/rows exist, otherwise
    returns *None* signalling that a fallback method is required.
    """
    try:
        # Collect *common stock* rows; if none, try any share class.
        equity_rows = get_equity_issuances(aid, share_class="Common")
        if not equity_rows:
            equity_rows = get_equity_issuances(aid)
    except sqlite3.OperationalError:
        # Database does not have the expected equity_issuances table.
        return None

    if not equity_rows:
        # No equity component recorded – trigger fallback.
        return None

    total_value = sum(r["total_value"] for r in equity_rows)
    total_shares = sum(r["shares_issued"] for r in equity_rows)
    return calculate_price_per_share(total_value, total_shares, precision=1)


def _price_via_legacy_columns(aid: int) -> float:
    """Legacy route: query `shares_issued` & `share_value_total` columns that
    exist in the *original* simple schema.
    """
    with closing(sqlite3.connect(DB_PATH)) as conn, closing(conn.cursor()) as cur:
        cur.execute(
            """
            SELECT shares_issued, share_value_total
            FROM acquisitions
            WHERE id = ?
            """,
            (aid,),
        )
        row = cur.fetchone()

    if row is None or row[0] is None or row[1] is None:
        raise ValueError(
            "Unable to locate equity information using either database schema."
        )

    shares, total_val = row
    return calculate_price_per_share(total_val, shares, precision=1)

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main(output_path: str):
    aid = _locate_acquisition_id()

    # 1️⃣  Try the augmented pathway first.
    price = _price_via_augmented_tables(aid)

    # 2️⃣  If that failed (None), fall back to legacy columns.
    if price is None:
        price = _price_via_legacy_columns(aid)

    # 3️⃣  Persist answer
    with open(output_path, "w") as f:
        f.write(str(price))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the estimated price per share of Hologic common stock used in the Biolucent acquisition (robust version).",
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    main(args.output)
