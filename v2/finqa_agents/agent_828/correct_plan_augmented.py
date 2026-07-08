import argparse
from tools_augmented import (
    list_equity_awards_by_company,
    get_total_fair_value,
    get_allocation_amount,
    compute_percentage,
)

def find_award_name(company_ticker: str, keyword: str) -> str:
    """Return the first award name for *company_ticker* that contains *keyword* (case-insensitive).

    A simple helper that mimics how an agent might need to scan the list of
    award names before selecting the exact one to query.
    """
    awards = list_equity_awards_by_company(company_ticker)
    for name in awards:
        if keyword.lower() in name.lower():
            return name
    raise ValueError(f"No award containing '{keyword}' found for {company_ticker}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Discover the equity award name we are interested in.
    # ------------------------------------------------------------------
    company = "HFC"
    # We know from the scenario the legacy award includes the keyword
    keyword = "Legacy Frontier Performance Share Units"
    award_name = find_award_name(company, keyword)

    # ------------------------------------------------------------------
    # Step 2: Fetch the total fair value as of 2011-07-01.
    # ------------------------------------------------------------------
    valuation_date = "2011-07-01"
    total_fair_value = get_total_fair_value(company, award_name, valuation_date)

    # ------------------------------------------------------------------
    # Step 3: Fetch the amount allocated to post-merger services.
    # ------------------------------------------------------------------
    post_merger_amount = get_allocation_amount(
        company,
        award_name,
        valuation_date,
        "Post-merger services",
    )

    # ------------------------------------------------------------------
    # Step 4: Convert to percentage string rounded to one decimal place.
    # ------------------------------------------------------------------
    percentage_str = compute_percentage(post_merger_amount, total_fair_value, precision=1)

    # ------------------------------------------------------------------
    # Step 5: Persist result for the evaluator.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(percentage_str)


if __name__ == "__main__":
    main()
