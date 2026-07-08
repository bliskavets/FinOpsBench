import argparse
from tools import (
    get_total_unconsolidated_jv_debt,
    get_company_share_unconsolidated_jv_debt,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan for answering the question:
#   "As of December 31, 2014, what was the proportionate share of the company’s
#    unconsolidated real estate joint ventures?"
#
# 1. Fetch the *total* aggregate debt of the unconsolidated JVs for the
#    statement date 2014-12-31.
# 2. Fetch the company’s *proportionate share* of that debt for the same date.
# 3. Compute the percentage = share / total * 100, rounded to one decimal
#    place, and format it with a trailing percent sign.
# ---------------------------------------------------------------------------

STATEMENT_DATE = "2014-12-31"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the answer using the predefined tool functions.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # 1. Retrieve data from the synthetic DB via tools.
    total_debt = get_total_unconsolidated_jv_debt(STATEMENT_DATE)
    company_share = get_company_share_unconsolidated_jv_debt(STATEMENT_DATE)

    if total_debt is None or company_share is None:
        raise ValueError(
            "Could not retrieve the necessary numbers from the database for the given date.")

    # 2. Calculate the percentage.
    answer = calculate_percentage(company_share, total_debt, decimals=1)

    # 3. Persist the result so that the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()