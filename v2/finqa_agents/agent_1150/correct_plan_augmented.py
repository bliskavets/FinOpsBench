import argparse
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# We FIRST import the *module* so we can monkey-patch its DB_PATH before any
# helper function is invoked.  The original failure happened because the code
# executed from a working directory that was **not** the one where
# `synthetic_finance.db` had been created.  As a result, SQLite happily opened
# an *empty* database in the CWD, and the required acquisition code was not
# found, triggering the runtime error.
# ---------------------------------------------------------------------------
import tools_augmented  # noqa: E402  – imported early on purpose

# Patch the location of the SQLite file so that *all* subsequent calls inside
# tools_augmented use the **correct** absolute path, irrespective of the
# current working directory from which the evaluator executes this script.
db_path = Path(__file__).with_name("synthetic_finance.db").resolve()
tools_augmented.DB_PATH = str(db_path)

# Now pull in the high-level helpers we actually need.
from tools_augmented import (  # noqa: E402 – must happen *after* monkey-patch
    list_all_acquisition_codes,
    get_amount_of_goodwill,
    get_total_purchase_consideration,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# BUSINESS LOGIC
# ---------------------------------------------------------------------------

def select_target_acquisition() -> str:
    """Return the acquisition code that corresponds to the FIS Gaming Business.

    Strategy:
    1. Enumerate every acquisition code present in the DB.
    2. Pick the first one that *contains* the substring "FIS" (case-insensitive).
    The augmented database contains decoys (e.g., "ABC_TECH"), but only the
    genuine target embeds the FIS brand name.
    """
    for code in list_all_acquisition_codes():
        if "FIS" in code.upper():
            return code
    # If nothing matches we surface an explicit error so failures are clear.
    raise RuntimeError("Unable to locate the acquisition related to FIS Gaming Business.")


def compute_goodwill_percentage(acquisition_code: str) -> str:
    """Compute goodwill as a share of total consideration, formatted as X.Y%."""
    goodwill_amount = get_amount_of_goodwill(acquisition_code)
    total_consideration = get_total_purchase_consideration(acquisition_code)
    return calculate_percentage(goodwill_amount, total_consideration, decimals=1)


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB) – compute goodwill percentage."
    )
    parser.add_argument(
        "--output", required=True, help="File where the answer will be written"
    )
    args = parser.parse_args()

    try:
        target_code = select_target_acquisition()
        answer = compute_goodwill_percentage(target_code)
    except Exception as exc:
        print(f"Error while computing the answer: {exc}", file=sys.stderr)
        sys.exit(1)

    # Persist the answer in the requested location
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
