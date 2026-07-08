import argparse
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the data-access layer (tools.py) can locate the SQLite file.
# ---------------------------------------------------------------------------
# The DB generator writes to "synthetic_finance.db" in the **package root**.
# tools.py looks for the file path contained in the environment variable
# ``SYNTHETIC_FINANCE_DB``; if that variable is not present it falls back to a
# wrong default (tools.db).  We therefore set the environment variable here
# *before* importing any helper functions from tools.py so that every
# subsequent connection attempt succeeds.
# ---------------------------------------------------------------------------

db_path = Path(__file__).with_name("synthetic_finance.db")
# Do not overwrite an explicit setting coming from the outside (tests, etc.).
os.environ.setdefault("SYNTHETIC_FINANCE_DB", str(db_path))

# Now the import is safe – tools.py will pick up the correct DB location.
from tools import get_amount_for_line_item, compute_percentage  # noqa: E402


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of net assets acquired that is attributable to goodwill."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Retrieve numeric inputs via the sanctioned data-access tools.
    # ---------------------------------------------------------------------
    goodwill_amount = get_amount_for_line_item("goodwill")
    net_assets_amount = get_amount_for_line_item("net_assets_acquired")

    if goodwill_amount is None or net_assets_amount is None:
        raise RuntimeError("Required line items not found in the database – DB may be corrupt.")

    # ---------------------------------------------------------------------
    # 2️⃣  Translate into percentage (no decimals required, conventional rounding).
    # ---------------------------------------------------------------------
    percentage_str = compute_percentage(goodwill_amount, net_assets_amount, decimals=0)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist result for the autograder.
    # ---------------------------------------------------------------------
    Path(args.output).write_text(percentage_str)


if __name__ == "__main__":
    main()
