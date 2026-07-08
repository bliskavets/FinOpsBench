import argparse
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic DB exists BEFORE importing the tools.
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"

if not Path(DB_PATH).exists():
    # Lazily generate the DB so that the script is fully stand-alone and
    # does not rely on an external orchestration step having already run.
    try:
        import synthetic_db_generator_augmented as _dbgen

        _dbgen.main()  # will create the DB at DB_PATH
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "synthetic_db_generator_augmented.py must be importable so that "
            "the database can be lazily generated inside correct_plan_augmented.py"
        ) from exc

# ---------------------------------------------------------------------------
# Now that the DB is guaranteed to be present, we can safely import the tools.
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_facilities,
    get_net_proceeds,
    sum_use_by_category_keyword,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Helper functions implementing the deterministic reasoning chain
# ---------------------------------------------------------------------------

def locate_may_2004_facility() -> int:
    """Return the *id* of the credit facility closed in May 2004.

    The synthetic data set is constructed so that exactly one facility name
    contains the substring "May 2004" (case-insensitive).
    """

    matches = search_facilities("may 2004")
    if not matches:
        # Fallback – occasionally data generators could abbreviate the month
        # or use a different case.  Widen the search heuristically.
        alt_matches = search_facilities("2004")
        for m in alt_matches:
            name_lower = m["facility_name"].lower()
            if "may" in name_lower and "2004" in name_lower:
                return m["id"]
        raise ValueError("Could not locate the May 2004 facility in the DB")

    # If multiple facilities somehow matched, the ground-truth one is the first
    # (they are ordered by closing_date ASC in the SQL query).
    return matches[0]["id"]


def compute_processing_fee_percent(facility_id: int) -> float:
    """Compute processing-fees & expenses as a percentage of net proceeds.

    Steps:
      1. Retrieve *net proceeds* metric for the facility.
      2. Sum the *use-of-proceeds* rows whose category mentions repayment of the
         previous credit facility.
      3. Fees & expenses  = Net proceeds − Amount used to repay previous debt.
      4. Return the percentage (rounded to 1 decimal place).
    """

    net_proceeds = get_net_proceeds(facility_id)
    amount_repaid_prev = sum_use_by_category_keyword(
        facility_id, "repay previous"
    )
    fees_and_expenses = net_proceeds - amount_repaid_prev
    return calculate_percentage(fees_and_expenses, net_proceeds, decimals=1)


# ---------------------------------------------------------------------------
# CLI entry point – mirrors the required signature for the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run deterministic plan and write the answer to --output."""

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    facility_id = locate_may_2004_facility()
    percent = compute_processing_fee_percent(facility_id)

    answer = f"{percent}%"  # Required format
    # Atomically write the answer
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()