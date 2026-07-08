import argparse
from pathlib import Path

# Import the *augmented* tool layer.
from tools_augmented import (
    list_companies,
    list_snapshot_years,
    get_snapshot_id,
    list_period_labels,
    get_period_payment,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Constants that define the target of the question.
# ---------------------------------------------------------------------------
COMPANY_NAME = "The Goldman Sachs Group, Inc."
AS_OF_YEAR = 2016
TARGET_PERIOD = "2018"


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage share of future minimum rental payments due in 2018 for Goldman Sachs.")
    parser.add_argument("--output", required=True, help="File to which the final answer string will be written.")
    args = parser.parse_args()

    # ----------------------------------------------------------------------
    # 1) Make sure the company actually exists in the database.  Demonstrates
    #    usage of *list_companies* – an agent will have to perform a similar
    #    discovery step before proceeding.
    # ----------------------------------------------------------------------
    companies_available = list_companies()
    if COMPANY_NAME not in companies_available:
        raise RuntimeError(f"Company '{COMPANY_NAME}' not present in DB. Available: {companies_available}")

    # ----------------------------------------------------------------------
    # 2) Verify that a lease snapshot for the requested *as_of_year* exists.
    #    This showcases the *list_snapshot_years* helper.
    # ----------------------------------------------------------------------
    available_years = list_snapshot_years(COMPANY_NAME)
    if AS_OF_YEAR not in available_years:
        raise RuntimeError(
            f"No snapshot for year {AS_OF_YEAR}. Years present for '{COMPANY_NAME}': {available_years}")

    # ----------------------------------------------------------------------
    # 3) Obtain the *snapshot_id* that uniquely identifies the correct lease
    #    disclosure.
    # ----------------------------------------------------------------------
    snapshot_id = get_snapshot_id(COMPANY_NAME, AS_OF_YEAR)

    # ----------------------------------------------------------------------
    # 4) Enumerate period labels to double-check that the desired one exists.
    # ----------------------------------------------------------------------
    period_labels = list_period_labels(snapshot_id, exclude_total=False)
    if TARGET_PERIOD not in period_labels:
        raise RuntimeError(
            f"Period '{TARGET_PERIOD}' not found in snapshot {snapshot_id}. Labels: {period_labels}")

    # ----------------------------------------------------------------------
    # 5) Fetch numeric amounts for both the *target* period (numerator) and
    #    the cumulative *total* row (denominator).
    # ----------------------------------------------------------------------
    amount_2018 = get_period_payment(snapshot_id, TARGET_PERIOD)
    amount_total = get_period_payment(snapshot_id, "total")

    # ----------------------------------------------------------------------
    # 6) Convert to a percentage string via the shared math helper.
    # ----------------------------------------------------------------------
    answer = calculate_percentage(amount_2018, amount_total, round_to=0)

    # ----------------------------------------------------------------------
    # 7) Persist the answer for the grading harness.
    # ----------------------------------------------------------------------
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
