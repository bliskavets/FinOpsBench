import argparse
from tools_augmented import (
    list_categories,
    list_obligation_types_by_category,
    get_obligation_amount,
    calculate_percentage,
)


def find_contractual_category() -> str:
    """Return the category name that contains the contractual obligations data.

    We assume the correct category includes the case-insensitive words
    "contractual" *and* "obligations". If more than one such category were to
    exist we simply pick the first.  Raises a KeyError if none found.
    """
    for cat in list_categories():
        if "contractual" in cat.lower() and "obligations" in cat.lower():
            return cat
    raise KeyError("No contractual obligations category found in DB.")


def pick_relevant_types(category: str):
    """Return a tuple (lease_type, total_type) looked up inside *category*."""
    types = list_obligation_types_by_category(category)
    lease_type = None
    total_type = None
    for t in types:
        lower = t.lower()
        if "lease" in lower and "obligation" in lower:
            lease_type = t
        if lower.strip() == "total":
            total_type = t
    if lease_type is None:
        raise KeyError("Lease obligation type not found in category list.")
    if total_type is None:
        # Fallback: some schemas may store the grand total outside the
        # category; in that case we can directly look it up by name.
        total_type = "total"
    return lease_type, total_type


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of total contractual obligations attributable to lease obligations using augmented tools.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # Step 1: identify the right category that holds contractual data
    contractual_category = find_contractual_category()

    # Step 2: within that category, locate the specific obligation type names
    lease_type, total_type = pick_relevant_types(contractual_category)

    # Step 3: query the 2008 total amounts for both lease and grand total
    fiscal_year = 2008
    lease_amount = get_obligation_amount(lease_type, fiscal_year, bucket="total")
    total_amount = get_obligation_amount(total_type, fiscal_year, bucket="total")

    # Step 4: compute percentage using the helper tool
    answer = calculate_percentage(lease_amount, total_amount)

    # Step 5: write answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
