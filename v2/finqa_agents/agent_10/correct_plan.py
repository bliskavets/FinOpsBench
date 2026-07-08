import argparse
import os

# Local package imports -------------------------------------------------------
# We generate the DB *on-demand* before querying it so the required table
# definitely exists when the tools run.  This avoids the runtime error that
# occurred previously ("no such table: plan_assets").
from synthetic_db_generator import create_db
from tools import fetch_net_assets, subtract_numbers, DB_PATH


# ----------------------------------------------------------------------------
# Deterministic solution (non-agent)
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute the change in net assets from 2007 to 2008.

    Steps
    -----
    1. Ensure the synthetic SQLite database exists (generate if necessary).
    2. Pull the 2008 and 2007 net-asset figures for the *General Mills Savings
       Plan* via the abstracted tool layer.
    3. Calculate the difference (2008 – 2007) using the arithmetic helper
       tool, rounded to one decimal place.
    4. Persist the answer to the path supplied by `--output`.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Make sure the DB exists with the correct schema & rows
    # ---------------------------------------------------------------------
    if not os.path.exists(DB_PATH):
        # (Re-)generate the database so subsequent tool calls succeed.
        create_db(DB_PATH)

    # ---------------------------------------------------------------------
    # 2️⃣  Retrieve source data via tools
    # ---------------------------------------------------------------------
    plan_name = "General Mills Savings Plan"
    assets_2008 = fetch_net_assets(plan_name, 2008)
    assets_2007 = fetch_net_assets(plan_name, 2007)

    # ---------------------------------------------------------------------
    # 3️⃣  Compute delta
    # ---------------------------------------------------------------------
    change = subtract_numbers(assets_2008, assets_2007)

    # ---------------------------------------------------------------------
    # 4️⃣  Write answer
    # ---------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
