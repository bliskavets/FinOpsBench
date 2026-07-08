import argparse
from typing import Optional
import os

# ---------------------------------------------------------------------------
# STEP 0 – Make **sure** the augmented DB exists and has the right schema.
#           We simply (re-)generate it every time this script is executed.
#           This avoids the situation where an *old* minimal DB is still
#           around under the same filename – exactly what triggered the
#           observed `sqlite3.OperationalError: no such table: plans`.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import create_augmented_db

# Default path used by the augmented tool-set
DB_FILE = "synthetic_finance.db"

# Generate / overwrite DB so that tools_augmented can safely connect to it.
create_augmented_db(DB_FILE)

# ---------------------------------------------------------------------------
# Now import the *tools* that rely on the fresh DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_plan_ids_by_approval,
    get_number_issued,
    get_number_remaining,
    compute_remaining_portion,
)

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------
FISCAL_YEAR_OF_INTEREST = 2018  # As per scenario / table

# ---------------------------------------------------------------------------
# Helper that encapsulates the reasoning chain
# ---------------------------------------------------------------------------

def find_answer() -> Optional[str]:
    """Return the sought-after percentage string or *None* if not found."""

    # 1️⃣  Identify plans approved by security holders
    plan_ids = get_plan_ids_by_approval("security_holders")
    if not plan_ids:
        return None

    # 2️⃣  For each candidate, attempt to fetch FY-2018 metrics
    for pid in plan_ids:
        issued = get_number_issued(pid, FISCAL_YEAR_OF_INTEREST)
        remaining = get_number_remaining(pid, FISCAL_YEAR_OF_INTEREST)

        # Skip any plan lacking either metric
        if issued is None or remaining is None:
            continue

        # 3️⃣  Compute and immediately return the desired portion
        return compute_remaining_portion(issued, remaining)

    # If none of the plans contained the required data
    return None

# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Execute the correct plan (augmented environment) to answer the question."
    )
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = find_answer()
    if answer is None:
        raise RuntimeError("Failed to compute the requested portion – no suitable plan found.")

    # Persist answer
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()