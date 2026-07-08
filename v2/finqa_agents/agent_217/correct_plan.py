import argparse

from tools import (
    get_dilutive_share_equivalents_from_share_based_plans,
    get_total_average_common_and_equivalent_shares_outstanding_assuming_dilution,
)


def main():
    """Compute and persist the answer to the dilution-percentage question.

    The helper `ratio_to_percentage` found in *tools.py* currently contains a
    formatting bug (invalid format specifier).  To keep this script
    self-contained and functional without modifying the shared utilities, we
    perform the percentage computation and formatting inline.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Compute the percentage of dilutive share equivalents from "
            "share-based plans relative to total diluted shares for FY 2014."
        )
    )
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Fetch required figures from the database via the public tools
    # ------------------------------------------------------------------
    numerator = get_dilutive_share_equivalents_from_share_based_plans(2014)
    denominator = get_total_average_common_and_equivalent_shares_outstanding_assuming_dilution(2014)

    # Both numbers are in *thousands* of shares, so units cancel out.
    percent_value = (numerator / denominator) * 100

    # Format to two decimal places followed by a percent sign, e.g. '2.23%'
    answer = f"{percent_value:.2f}%"

    # ------------------------------------------------------------------
    # 2️⃣  Persist answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
