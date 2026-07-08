import argparse
from tools_augmented import (
    list_venture_types,
    list_debt_categories,
    list_available_currencies,
    get_total_debt_billion,
    get_company_share_debt_billion,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Correct plan (augmented environment)
# ---------------------------------------------------------------------------
# Goal: answer
#   "As of December 31, 2014, what was the proportionate share of the company’s
#    unconsolidated real-estate joint ventures?"
# 
# Steps we purposely make explicit so that an autonomous agent could reproduce
# them using the same tool calls:
#   1. Discover the venture_type labels known to the DB and pick the one that
#      matches the wording – "unconsolidated".
#   2. Discover the debt categories present; we need the overall, i.e.
#      "aggregate".
#   3. Find out which currencies have total-debt figures for that slice on the
#      statement date (2014-12-31).  We expect ["USD"] but do not hard-code it.
#   4. Retrieve the *total* and the *company-share* debt amounts (in billions).
#   5. Compute the proportionate share percentage.
#   6. Persist the answer to <output> so the evaluation harness can compare it.
# ---------------------------------------------------------------------------

STATEMENT_DATE = "2014-12-31"
TARGET_VENTURE_TYPE = "unconsolidated"  # expecting it to be present
TARGET_DEBT_CATEGORY = "aggregate"      # likewise


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute correct answer inside the augmented synthetic env.")
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # 1. Sanity-check that the venture type we need exists in the DB.
    venture_types = list_venture_types()
    if TARGET_VENTURE_TYPE not in venture_types:
        raise RuntimeError(
            f"Required venture_type '{TARGET_VENTURE_TYPE}' not present in DB: {venture_types}")

    # 2. Sanity-check debt category.
    debt_categories = list_debt_categories()
    if TARGET_DEBT_CATEGORY not in debt_categories:
        raise RuntimeError(
            f"Debt category '{TARGET_DEBT_CATEGORY}' missing: {debt_categories}")

    # 3. Determine available currencies for the slice; pick the first (should be USD).
    currencies = list_available_currencies(STATEMENT_DATE, TARGET_VENTURE_TYPE, TARGET_DEBT_CATEGORY)
    if not currencies:
        raise RuntimeError("No currencies found for the requested data slice – DB inconsistent.")
    currency = currencies[0]

    # 4. Fetch numeric values via dedicated tools.
    total_debt = get_total_debt_billion(
        TARGET_VENTURE_TYPE, STATEMENT_DATE, TARGET_DEBT_CATEGORY, currency
    )
    company_share = get_company_share_debt_billion(
        TARGET_VENTURE_TYPE, STATEMENT_DATE, TARGET_DEBT_CATEGORY, currency
    )

    if total_debt is None or company_share is None:
        raise RuntimeError("Failed to retrieve necessary debt figures from DB.")

    # 5. Compute percentage.
    answer = calculate_percentage(company_share, total_debt, decimals=1)

    # 6. Write out the answer.
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
