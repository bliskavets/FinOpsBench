import argparse
import os
import subprocess
import sys

# ---------------------------------------------------------------------------
# Tool imports (abstract DB access)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_allocation_item_amount,
    calculate_percentage,
)

DB_PATH = "synthetic_finance.db"  # must match the path hard-coded inside tools_augmented.py

# ---------------------------------------------------------------------------
# Helper: ensure the augmented DB exists before we start querying tools
# ---------------------------------------------------------------------------

def _ensure_database_present() -> None:
    """Create the augmented synthetic DB if it is missing.

    When the evaluation harness invokes *correct_plan_augmented.py* it may do so
    in a completely fresh working directory.  Therefore we defensively generate
    the DB on-the-fly when it is not yet present so that the subsequent tool
    calls succeed.
    """

    if os.path.exists(DB_PATH):
        return  # nothing to do

    # The generator lives in the same folder as this script.  To keep things
    # simple (and avoid having to fiddle with its argparse expectations) we
    # spawn it as a subprocess.
    generator_script = os.path.join(os.path.dirname(__file__), "synthetic_db_generator_augmented.py")
    subprocess.run([sys.executable, generator_script, "--output", DB_PATH], check=True)


# ---------------------------------------------------------------------------
# Main routine
# ---------------------------------------------------------------------------

def main():
    """Compute the percentage of goodwill in SpringSoft’s total purchase allocation."""

    parser = argparse.ArgumentParser(
        description="Correct plan (augmented) — calculate goodwill percentage for SpringSoft acquisition."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    # 0️⃣  Make sure the DB exists (needed for every subsequent tool call)
    _ensure_database_present()

    # 1️⃣  Discover the SpringSoft acquisition among the available ones
    target_name = None
    for name in list_acquisitions():
        if name.lower() == "springsoft":
            target_name = name  # preserve original casing
            break

    if target_name is None:
        raise RuntimeError("SpringSoft acquisition not found in the database; cannot proceed.")

    # 2️⃣  Resolve its internal ID (indirection hop)
    acq_id = get_acquisition_id(target_name)

    # 3️⃣  Pull the two numeric operands
    goodwill_amount = get_allocation_item_amount(acq_id, "goodwill")
    total_allocation = get_total_purchase_allocation(acq_id)

    # 4️⃣  Convert to percentage via helper tool
    answer = calculate_percentage(goodwill_amount, total_allocation)

    # 5️⃣  Persist for the auto-grader
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()