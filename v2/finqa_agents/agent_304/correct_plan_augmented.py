import argparse
from typing import Optional

from tools_augmented import (
    list_cost_types_for_report,
    get_unrecognized_cost,
    normalise_amount_to_billions,
    get_recognition_period,
    compute_annualised_cost,
)


TARGET_DATE = "2009-12-31"
TARGET_COST_TYPE = "unvested_stock_awards"  # what we expect to find, but will verify dynamically


def find_target_cost_type(report_date: str) -> Optional[str]:
    """Return the exact spelling of the cost-type we need for the given report date."""
    cost_types = list_cost_types_for_report(report_date)
    for ct in cost_types:
        if ct.lower() == TARGET_COST_TYPE:
            return ct  # Return the DB-canonical spelling
    return None


def compute_answer() -> str:
    # 1. Identify the relevant cost type for 2009-12-31 ---------------------
    cost_type = find_target_cost_type(TARGET_DATE)
    if cost_type is None:
        raise ValueError(
            f"Could not locate the '{TARGET_COST_TYPE}' entry for {TARGET_DATE}."
        )

    # 2. Retrieve the raw unrecognised cost (might be in millions OR billions)
    raw_cost_info = get_unrecognized_cost(TARGET_DATE, cost_type)
    if raw_cost_info is None:
        raise ValueError("Cost information missing from DB – corrupt fixture?")

    total_cost_billion = normalise_amount_to_billions(
        raw_cost_info["amount"], raw_cost_info["unit"]
    )

    # 3. Fetch the recognition period (in years) ----------------------------
    recognition_period_years = get_recognition_period(TARGET_DATE, cost_type)
    if recognition_period_years is None:
        raise ValueError("Recognition period data missing from DB – corrupt fixture?")

    # 4. Annualise -----------------------------------------------------------
    annual_cost_billion = compute_annualised_cost(
        total_cost_billion, recognition_period_years
    )

    # 5. Round to 2 decimals to match reference format (e.g. "1.23")
    return f"{annual_cost_billion:.2f}"


def main():
    parser = argparse.ArgumentParser(
        description="Compute annual anticipated unrecognized compensation cost using augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer_str = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
