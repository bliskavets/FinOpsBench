import argparse
from tools_augmented import (
    list_available_report_dates,
    get_disclosure_id,
    get_category_id,
    get_official_total_net_notional,
    get_category_notional,
)


TARGET_DATE = "2018-05-27"  # derived from the narrative portion of the scenario
TARGET_CATEGORY = "Agriculture"


def choose_target_report_date() -> str:
    """Return the report date that matches the textual scenario (May 27 2018)."""
    # Although we *know* the target date from the scenario, we still validate
    # that it exists in the database so that the script fails loudly if the
    # seed data ever changes.
    available = list_available_report_dates()
    if TARGET_DATE not in available:
        raise RuntimeError(
            f"Expected report date {TARGET_DATE} not found in database. "
            f"Available dates: {available}"
        )
    return TARGET_DATE


def compute_ag_portion(report_date: str) -> str:
    """Compute the Agriculture-related share of net notional for the date."""
    # 1. Look up internal IDs.
    disclosure_id = get_disclosure_id(report_date)
    category_id = get_category_id(TARGET_CATEGORY)

    # 2. Fetch the relevant numeric values (both in millions USD).
    total_notional = get_official_total_net_notional(disclosure_id)
    ag_notional = get_category_notional(disclosure_id, category_id)

    if total_notional == 0:
        raise ValueError("Total net notional cannot be zero when computing a share.")

    # 3. Compute the percentage (single decimal place as in the example answer).
    share_pct = ag_notional / total_notional * 100
    return f"{share_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to.")
    args = parser.parse_args()

    target_date = choose_target_report_date()
    answer = compute_ag_portion(target_date)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
