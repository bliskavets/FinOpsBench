import argparse
import sqlite3
import os

from tools_augmented import (
    get_yearly_metric_amount_thousand,
    convert_thousand_to_million,
    calculate_difference,
    format_percentage,
)

# We import the DB generator so we can (re-)build the augmented database on
# the fly if it has not yet been created for the current test run.  This
# guarantees that the expected *years / metrics* schema exists.
try:
    import synthetic_db_generator_augmented as dbgen
except ImportError:
    dbgen = None  # Should never happen inside the prepared environment

DB_PATH = "synthetic_finance.db"  # Must match tools_augmented.DB_PATH

def ensure_augmented_db_exists() -> None:
    """Create the *augmented* synthetic database if it is missing **or** if it
    was created earlier by the *minimal* generator (which lacks the `years`
    table that the augmented tool-set expects)."""
    need_build = False

    if not os.path.exists(DB_PATH):
        need_build = True
    else:
        # Inspect existing file: does it already contain the `years` table?
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cur = conn.cursor()
                cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='years';")
                if cur.fetchone() is None:
                    need_build = True  # minimal DB detected
        except sqlite3.DatabaseError:
            # Corrupt or incompatible file – rebuild from scratch
            need_build = True

    if need_build:
        # (Re)build the database using the augmented generator.
        if dbgen is None:
            raise RuntimeError("Augmented DB generator module could not be imported.")
        # Invoke its CLI `main` programmatically with the default arguments.
        dbgen.main()


def main():
    parser = argparse.ArgumentParser(description="Compute the percentage decline in Free Cash Flow for 2013.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Ensure the enhanced DB schema/data are available *before* we run any
    # augmented-tools look-ups.
    # ------------------------------------------------------------------
    ensure_augmented_db_exists()

    # -------------------------------------------------------------
    # Step-1: Fetch raw yearly amounts (stored in *thousands* USD)
    # -------------------------------------------------------------
    YEAR = 2013
    cash_ops_thousand = get_yearly_metric_amount_thousand(
        YEAR, "cash_provided_by_operating_activities"
    )
    fcf_thousand = get_yearly_metric_amount_thousand(YEAR, "free_cash_flow")

    # -------------------------------------------------------------
    # Step-2: Convert units from thousands ➜ millions of USD
    # -------------------------------------------------------------
    cash_ops_million = convert_thousand_to_million(cash_ops_thousand)
    fcf_million = convert_thousand_to_million(fcf_thousand)

    # -------------------------------------------------------------
    # Step-3: Calculate absolute decline (cash_ops − fcf)
    # -------------------------------------------------------------
    decline_abs = calculate_difference(cash_ops_million, fcf_million)

    # -------------------------------------------------------------
    # Step-4: Express the decline as a percentage of cash_ops
    # -------------------------------------------------------------
    decline_pct_str = format_percentage(decline_abs, cash_ops_million, precision=1)

    # -------------------------------------------------------------
    # Step-5: Persist answer to the designated output file
    # -------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(decline_pct_str)


if __name__ == "__main__":
    main()
