import argparse
from pathlib import Path

# -----------------------------------------------------------------------------
# Ensure the *augmented* SQLite database is present.  We lazily create it on
# first run so that the script remains fully self-contained.
# -----------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance_augmented.db")


def _ensure_augmented_db():
    if _DB_PATH.exists():
        return  # already present

    import synthetic_db_generator_augmented as _dbgen  # local import to avoid cost if not needed

    conn = _dbgen.make_connection(_DB_PATH)
    try:
        _dbgen.create_schema(conn)
        _dbgen.insert_seed_data(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# With the DB guaranteed to exist we can safely import the tool layer
# -----------------------------------------------------------------------------
_ensure_augmented_db()

from tools_augmented import (  # noqa: E402 (import after DB setup is intentional)
    list_repurchase_period_ids,
    get_period_label,
    list_transaction_ids,
    get_transaction_shares,
    get_transaction_price,
)


# -----------------------------------------------------------------------------
# Helper functions implementing the reasoning chain
# -----------------------------------------------------------------------------

def _locate_december_2018_period() -> int:
    """Return the *period_id* corresponding to the December 2–29 2018 window."""
    for pid in list_repurchase_period_ids():
        label = get_period_label(pid).lower()
        # We treat any period whose label starts with "december 2 2018" as the
        # target.  This guards against possible phrasing variations (e.g., dashes,
        # arrows, etc.).
        if label.startswith("december 2 2018"):
            return pid
    raise RuntimeError("December 2018 repurchase period not found in DB")


def _compute_cash_outflow_millions(period_id: int) -> float:
    """Sum *shares × price* for every transaction in `period_id` (millions USD)."""
    total_dollars = 0.0
    for txn_id in list_transaction_ids(period_id):
        shares = get_transaction_shares(txn_id)
        price = get_transaction_price(txn_id)
        total_dollars += shares * price
    return round(total_dollars / 1_000_000, 1)


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the cash outflow (millions USD) from the share repurchase during December 2018."
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written as plain text")
    args = parser.parse_args()

    dec_pid = _locate_december_2018_period()
    answer = _compute_cash_outflow_millions(dec_pid)

    Path(args.output).write_text(str(answer))


if __name__ == "__main__":
    main()
