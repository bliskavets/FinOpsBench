import argparse

from tools_augmented import (
    calculate_pending_asbestos_cases,
    compute_percentage_change,
)


def main() -> None:
    """Derive the 2010 percentage decline in asbestos cases vs. 2009.

    The augmented tool-set only exposes granular activity data (starting cases,
    adjustments, new filings, resolutions).  Therefore the first hop is to
    *derive* the pending number for each year via
    ``calculate_pending_asbestos_cases``.  The second hop is to convert the two
    absolute figures into a formatted percentage change string using the generic
    ``compute_percentage_change`` helper.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be stored."
    )
    args = parser.parse_args()

    # ── Hop 1:  aggregate granular activity data → year-end pending case count
    pending_2009 = calculate_pending_asbestos_cases(2009)  # expected 526
    pending_2010 = calculate_pending_asbestos_cases(2010)  # expected 499

    # ── Hop 2:  translate absolute change into a human-readable percentage string
    answer = compute_percentage_change(pending_2009, pending_2010, decimals=1)

    # Persist the result so the evaluation harness can pick it up.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
