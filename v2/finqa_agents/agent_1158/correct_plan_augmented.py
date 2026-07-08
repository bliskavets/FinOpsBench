import argparse
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Point the helper layer to the right SQLite file.
# ---------------------------------------------------------------------------
# Both `synthetic_db_generator_augmented.py` **and** the tool layer expect the
# DB to live in the project root under the canonical name
# "synthetic_finance.db".  We export the absolute path via the environment so
# that `tools_augmented.py` can discover it regardless of the current working
# directory from which this script is launched.
# ---------------------------------------------------------------------------
_DB_FILE = Path(__file__).with_name("synthetic_finance.db")
os.environ.setdefault("SYNTHETIC_FINANCE_DB", str(_DB_FILE))

# Now the database location is fixed → we can safely import the tool layer.
from tools_augmented import (  # noqa: E402  (import after env-var set)
    list_acquisitions_by_acquirer,
    get_amount_for_item,
    compute_percentage,
)


# ----------------------------------------------------------------------------
# STEP-BY-STEP PLAN (encoded as straightforward Python)
# ----------------------------------------------------------------------------
# 1. Look-up all acquisitions where the *acquirer* equals "AES" (case-agnostic).
# 2. Select the correct acquisition id.  The augmented DB generator only
#    inserts a single AES deal, nevertheless we explicitly pick the *first*
#    match to remain robust should additional noisy AES transactions be added
#    in the future.
# 3. Retrieve the numeric amounts for the two relevant line-items: “goodwill”
#    and “net_assets_acquired”.
# 4. Convert the fraction goodwill / net_assets_acquired to a human-readable
#    percentage string using the provided helper.
# 5. Persist the answer for the autograder.
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute what percentage of net assets acquired is attributable to "
            "goodwill (augmented DB version)."
        )
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer will be written"
    )
    args = parser.parse_args()

    # ---- 1️⃣  Fetch AES acquisitions ------------------------------------
    aes_acqs = list_acquisitions_by_acquirer("AES")
    if not aes_acqs:
        raise RuntimeError("No acquisitions found for acquirer 'AES' – DB corrupt?")

    # ---- 2️⃣  Pick the first / only AES acquisition ---------------------
    # (If multiple rows ever exist, more sophisticated filtering might be
    # necessary. For now, all rows refer to the same DPL 2011 deal.)
    aes_acq_id = aes_acqs[0]["id"]

    # ---- 3️⃣  Retrieve numeric inputs -----------------------------------
    goodwill_amt = get_amount_for_item(aes_acq_id, "goodwill")
    net_assets_amt = get_amount_for_item(aes_acq_id, "net_assets_acquired")

    if goodwill_amt is None or net_assets_amt is None:
        raise RuntimeError("Required line items missing from DB for acquisition id %s" % aes_acq_id)

    # ---- 4️⃣  Percentage calculation ------------------------------------
    answer_str = compute_percentage(goodwill_amt, net_assets_amt, decimals=0)

    # ---- 5️⃣  Write to disk ---------------------------------------------
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
