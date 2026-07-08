import argparse
from pathlib import Path

# Import the tool abstractions built on top of the *augmented* DB
from tools_augmented import (
    resolve_account_id,
    get_year_end_balance,
    compute_abs_difference,
)

# We reuse the DB generator to guarantee that the SQLite file exists.
import synthetic_db_generator_augmented as db_gen


# ---------------------------------------------------------------------------
# Internal helpers -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _ensure_augmented_db() -> None:
    """Create the augmented SQLite database if it is not yet present."""
    db_path = Path(__file__).parent / "synthetic_finance.db"
    if not db_path.exists():
        # Create the database in-place (overwrites if somehow corrupted)
        db_gen.create_augmented_db(db_path)


# ---------------------------------------------------------------------------
# Core logic -----------------------------------------------------------------
# ---------------------------------------------------------------------------

def main(output_path: str) -> None:
    """Compute the decrease from 2017 to 2018 and persist the answer."""
    # 1. Make sure our richer synthetic DB is available ---------------------
    _ensure_augmented_db()

    # 2. Resolve the canonical account_id for the allowance account ---------
    allowance_id = resolve_account_id("Allowance for Uncollectible Accounts")

    # 3. Fetch the December-31 balances for the two target years ------------
    bal_2018 = get_year_end_balance(allowance_id, 2018)
    bal_2017 = get_year_end_balance(allowance_id, 2017)

    # 4. Compute the absolute numeric difference ---------------------------
    decrease = compute_abs_difference(bal_2018, bal_2017)

    # 5. Serialize result (strip trailing .0 for integers) ------------------
    answer_str = str(int(decrease)) if decrease.is_integer() else str(decrease)
    with open(output_path, "w") as fh:
        fh.write(answer_str)


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the decrease in the allowance balance from 2017 to 2018 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()
    main(args.output)
