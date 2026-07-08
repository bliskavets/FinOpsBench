import argparse
from pathlib import Path
import statistics

# Import ONLY the augmented-version tools.  These provide a higher-friction
# interface (multiple indirections) compared to the simple toolkit.
from tools_augmented import (
    list_available_fiscal_years,      # useful for sanity-checks / debugging
    get_year_ids_in_range,
    get_category_id_by_name,
    get_deduction_amount,
)


TARGET_PERIOD_START = 2003
TARGET_PERIOD_END   = 2006
TARGET_CATEGORY_NAME = "disposition and retirements"


def fetch_relevant_deduction_amounts():
    """Follow a *multi-hop* path through the augmented schema to get numbers.

    Steps
    -----
    1. Translate the target fiscal-year range (2003-2006) into *row IDs* from
       the `fiscal_years` table (because the amounts table references IDs, not
       the raw years).
    2. Resolve the textual category name ("disposition and retirements") into
       its primary-key from `deduction_categories`.
    3. For every year-ID, look up the deduction amount for that
       (year, category) pair.

    We silently *skip* years in the range that have no matching deduction row –
    this mirrors the behaviour of the non-augmented solution and keeps the
    logic robust if some fiscal years legitimately have zero relevant
    deductions.
    """
    year_ids = get_year_ids_in_range(TARGET_PERIOD_START, TARGET_PERIOD_END)
    if not year_ids:
        raise RuntimeError("No fiscal-year IDs returned for the target range – database may be corrupted.")

    category_id = get_category_id_by_name(TARGET_CATEGORY_NAME)

    amounts = []
    for fy_id in year_ids:
        amt = get_deduction_amount(fy_id, category_id)
        if amt is not None:
            amounts.append(float(amt))

    if not amounts:
        raise RuntimeError("No deduction amounts found for the requested years & category.")

    return amounts


def compute_average(amounts):
    """Return the arithmetic mean rounded to two decimals (standard rounding)."""
    avg = statistics.mean(amounts)
    return round(avg, 2)


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute average deductions 2003-2006"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Execute the retrieval & computation steps.
    # ------------------------------------------------------------------
    deduction_amounts = fetch_relevant_deduction_amounts()
    average_value = compute_average(deduction_amounts)

    # Format as a fixed two-decimal string, e.g. "9813.67"
    answer_str = f"{average_value:.2f}"

    # Persist the answer for the evaluation harness.
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
