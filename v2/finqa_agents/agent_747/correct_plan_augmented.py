import argparse
from pathlib import Path

# Import ONLY THROUGH the public helper layer.
from tools_augmented import (
    get_company_id,
    get_index_base_date,
    get_year_end_index_value,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Deterministic solution that leverages the *augmented* tool-set \n"  # noqa: E501
        "to answer: ‘What was the percentage of cumulative return for LKQ "
        "Corporation for the five years ended 12/31/2012?’"
    )
    parser.add_argument("--output", required=True, help="Path to write the single-line answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Resolve LKQ's internal primary-key id (required for the other tools).
    # ------------------------------------------------------------------
    company_name = "LKQ Corporation"
    lkq_id = get_company_id(company_name)

    # ------------------------------------------------------------------
    # 2) Verify (for completeness) what the base year is.  Although not strictly
    #    necessary to compute the answer, it demonstrates how an agent might
    #    chain helpers and guards against a mismatched starting point if the
    #    data ever changes.
    # ------------------------------------------------------------------
    base_date = get_index_base_date(lkq_id)  # Expecting "2007-12-31".
    if base_date != "2007-12-31":
        raise RuntimeError(
            f"Unexpected base date {base_date!r} for LKQ – the correct plan assumes 2007-12-31 as the base year."
        )

    # ------------------------------------------------------------------
    # 3) Fetch the end-of-year index values for both the base and terminal years.
    # ------------------------------------------------------------------
    start_value = get_year_end_index_value(lkq_id, 2007)
    end_value = get_year_end_index_value(lkq_id, 2012)

    # ------------------------------------------------------------------
    # 4) Transform into a percentage.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(start_value, end_value)

    # Round to the nearest integer, then format with a percent sign, matching
    # the phrasing of the original question.
    answer_str = f"{int(round(pct_change))}%"

    # ------------------------------------------------------------------
    # 5) Persist the answer so that the test harness can verify it.
    # ------------------------------------------------------------------
    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
