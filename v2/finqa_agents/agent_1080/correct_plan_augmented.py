import argparse

from tools_augmented import (
    list_reporting_periods,
    get_summary_for_period,
)


def determine_relevant_period() -> str:
    """Pick the reporting period that corresponds to the fiscal-2019 Q2 event.

    The scenario narrative explicitly states that the impairment assessment
    occurred "as of the first day of the second quarter of fiscal 2019" and the
    charges were recorded on 25-Nov-2018 (within Q2-2019).  Therefore we look
    for a period label that matches "Q2-2019" among the periods present in the
    database.
    """
    for period in list_reporting_periods():
        if period.upper() == "Q2-2019".upper():
            return period
    raise ValueError("Relevant reporting period 'Q2-2019' not found in DB")


def compute_net_income_reduction() -> float:
    """Use the reported consolidated summary for the identified period."""
    period = determine_relevant_period()
    summary = get_summary_for_period(period)
    if not summary:
        raise RuntimeError(f"No impairment summary found for period {period}")
    return float(summary["total_impairment"])


def main(output_path: str):
    answer_value = compute_net_income_reduction()
    # The expected answer format is a plain number (in millions of USD)
    with open(output_path, "w") as f:
        f.write(f"{answer_value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the reduction in net income due to impairment charges (augmented plan).")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    main(args.output)