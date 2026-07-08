import argparse

from tools_augmented import (
    get_primary_company_name,
    list_financial_item_names,
    get_company_financial_amount,
    calculate_ratio,
)


TARGET_KEYWORDS = {"reinsurance", "premium", "receivable"}


def _identify_target_item(item_names):
    """Return the financial item name that most likely corresponds to the
    reinsurance & premium receivables figure.

    A very naive keyword–matching heuristic is used so that the code does *not*
    rely on hard-coding the exact string.
    """
    for name in item_names:
        lower = name.lower()
        if all(kw in lower for kw in TARGET_KEYWORDS):
            return name
    raise ValueError("Could not locate the required financial item in the list.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute ratio of reinsurance & premium receivables 2014/2013 using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Step 1: Determine which company the scenario refers to.
    primary_company = get_primary_company_name()

    # Step 2: Discover the exact financial item name the DB uses for the receivables.
    all_items = list_financial_item_names(primary_company)
    target_item = _identify_target_item(all_items)

    # Step 3: Fetch the numeric amounts for 2014 and 2013 via high-level tool.
    amt_2014 = get_company_financial_amount(primary_company, target_item, 2014)
    amt_2013 = get_company_financial_amount(primary_company, target_item, 2013)

    # Step 4: Compute the ratio using the shared utility.
    ratio = calculate_ratio(amt_2014, amt_2013)

    # Step 5: Persist the answer.
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()