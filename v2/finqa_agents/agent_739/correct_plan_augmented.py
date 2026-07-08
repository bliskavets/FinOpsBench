import argparse
import os

# 1️⃣  Ensure the *augmented* SQLite database exists **with the right schema**
# -----------------------------------------------------------------------
# In the evaluation harness, another script may have already created a
# *base* version of `synthetic_finance.db` (with the simpler schema that
# lacks `acquisition_id`).  That causes our SQL queries – which expect the
# augmented schema – to fail with:
#     sqlite3.OperationalError: no such column: a.acquisition_id
#
# To make the pipeline self-contained and robust we (re)generate the
# augmented DB *every* time this script runs.
# -----------------------------------------------------------------------
from synthetic_db_generator_augmented import build_augmented_database

DB_PATH = "synthetic_finance.db"  # must match the path used by tools_augmented

if not os.path.exists(DB_PATH):
    # No DB at all – simply create it.
    build_augmented_database(DB_PATH)
else:
    # A DB file exists already.  It might carry the wrong (base) schema, so we
    # rebuild unconditionally to guarantee compatibility with the augmented
    # tool-layer.
    build_augmented_database(DB_PATH)

# 2️⃣  Import the higher-level helper tools that operate on the *augmented* DB
# -----------------------------------------------------------------------
from tools_augmented import (
    get_acquisition_id,
    sum_allocation_for_type,
    get_total_purchase_price,
    calculate_ratio,
)

# 3️⃣  Constants describing the target acquisition
# -----------------------------------------------------------------------
ACQUIRER = "Synopsys"      # acquiring company
TARGET   = "Synplicity"    # target company


def main() -> None:
    """Deterministically compute the required percentage answer and write it
    to the path provided via --output."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer string.")
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # Step-1: Resolve the acquisition_id for Synopsys ▸ Synplicity
    # -------------------------------------------------------------------
    acq_id = get_acquisition_id(ACQUIRER, TARGET)

    # -------------------------------------------------------------------
    # Step-2: Aggregate all *identifiable intangible* allocations for that
    #         acquisition (USD)
    # -------------------------------------------------------------------
    intangible_usd = sum_allocation_for_type(acq_id, asset_type="intangible")

    # -------------------------------------------------------------------
    # Step-3: Fetch the *total purchase price consideration* (USD)
    # -------------------------------------------------------------------
    total_purchase_usd = get_total_purchase_price(acq_id)

    # -------------------------------------------------------------------
    # Step-4: Compute the percentage and round to nearest integer
    # -------------------------------------------------------------------
    pct = calculate_ratio(intangible_usd, total_purchase_usd)
    answer = f"{round(pct)}%"

    # -------------------------------------------------------------------
    # Step-5: Persist
    # -------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
