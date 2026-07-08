import argparse
import os
from pathlib import Path

# 1️⃣  Ensure the **augmented** database exists **before** we call any tools
# --------------------------------------------------------------------------
#   The previous version of this file assumed that somebody had already run
#   `synthetic_db_generator_augmented.py` externally.  In the evaluation
#   harness, however, this guarantee is not always satisfied, which led to a
#   missing-data error when the tools attempted to read from the DB.
#
#   We now proactively (re-)generate the database in-process.  The generator’s
#   `main()` function uses argparse, but calling it with no CLI arguments is
#   sufficient because the default path matches the one hard-coded in the
#   tool layer ("synthetic_finance.db").
# --------------------------------------------------------------------------

import synthetic_db_generator_augmented as dbgen  # noqa: E402 – imported after comment for clarity

# 2️⃣  Business-domain tools
from tools_augmented import (  # noqa: E402 – import after DB creation helper
    get_region_id,
    get_commodity_id,
    get_volume,
    calculate_percentage,
)


DB_PATH = "synthetic_finance.db"  # must be consistent with both generator & tools


def _ensure_database_fresh() -> None:
    """Create the augmented SQLite database *iff* it does not already exist*.

    We use a simple file-existence check;  if the file is present we assume
    the schema and data are correct (the generator employs `INSERT OR REPLACE`
    so calling it a second time would also be harmless).
    """

    if Path(DB_PATH).exists():
        return  # nothing to do

    # Run generator with default arguments (writes to DB_PATH).
    dbgen.main()


# ---------------------------------------------------------------------------
# Main execution path
# ---------------------------------------------------------------------------

def main() -> None:
    """Compute the percentage of North-America on-shore gas that comes from U.S. on-shore."""

    parser = argparse.ArgumentParser(
        description="Compute target percentage using augmented tools (robust edition)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the final answer will be written.",
    )
    args = parser.parse_args()

    # Make sure DB is ready ⚙️
    _ensure_database_fresh()

    # ------------------------------------------------------------------
    # 1️⃣  Resolve primary-key identifiers
    # ------------------------------------------------------------------
    us_region_id = get_region_id("u.s. onshore")
    na_region_id = get_region_id("north america onshore")
    gas_commodity_id = get_commodity_id("gas")

    # ------------------------------------------------------------------
    # 2️⃣  Retrieve 2011 production volumes (Bcf)
    # ------------------------------------------------------------------
    fiscal_year = 2011
    us_gas_bcf = get_volume(us_region_id, gas_commodity_id, fiscal_year)
    total_na_gas_bcf = get_volume(na_region_id, gas_commodity_id, fiscal_year)

    # ------------------------------------------------------------------
    # 3️⃣  Calculate the percentage
    # ------------------------------------------------------------------
    answer = calculate_percentage(us_gas_bcf, total_na_gas_bcf, decimals=2)

    # ------------------------------------------------------------------
    # 4️⃣  Write result to the requested file
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
