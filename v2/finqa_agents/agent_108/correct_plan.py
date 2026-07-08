import argparse
from tools import (
    list_plan_categories,
    fetch_outstanding_securities,
    fetch_remaining_authorized_securities,
)


def find_approved_category(categories):
    """Return the entry in *categories* that corresponds to plans approved by security holders.
    The synthetic DB stores it simply as "approved", but we keep the matcher generic so that the
    logic would still work if the literal changes (e.g. "security-holder approved").
    """
    for cat in categories:
        if "approved" in cat.lower():
            return cat
    raise ValueError("Could not locate an 'approved' plan category in the database")


def compute_issued_percentage():
    # 1. Discover what plan categories exist (tool hop 1)
    categories = list_plan_categories()

    # 2. Identify the category referring to equity-compensation plans approved by security holders
    approved_category = find_approved_category(categories)

    # 3. Fetch granular figures (two additional tool hops)
    outstanding = fetch_outstanding_securities(approved_category)
    remaining = fetch_remaining_authorized_securities(approved_category)

    # 4. Simple arithmetic to compute the percentage already issued
    total_authorised = outstanding + remaining
    if total_authorised == 0:
        raise ZeroDivisionError("Total authorised securities cannot be zero when computing proportion issued")

    issued_pct = 100 * outstanding / total_authorised
    return issued_pct


def main():
    parser = argparse.ArgumentParser(description="Compute what portion of approved securities is issued")
    parser.add_argument("--output", required=True, help="Path to a file where the answer will be stored")
    args = parser.parse_args()

    percentage = compute_issued_percentage()

    # Round to single-decimal precision, matching typical disclosure style (e.g. 39.9%)
    answer_str = f"{percentage:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()