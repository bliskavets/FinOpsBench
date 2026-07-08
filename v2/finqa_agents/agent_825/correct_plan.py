import argparse

from tools import (
    list_obligation_categories,
    get_total_payments,
    get_payments_due_after_2024,
)


def locate_long_term_debt_category() -> str:
    """Return the exact category name for long-term debt (excluding capital leases).

    The wording in the disclosure is "long-term debt (excl. capital leases)".  That
    phrase unfortunately *does* contain the word "capital" (inside the explanatory
    parentheses), which broke the previous heuristic that simply excluded any
    category containing the token "capital".  

    Updated strategy:
    1. Prefer a category that *starts with* the canonical stem "long-term debt".
    2. If not found, fall back to a more generic check that it contains both
       "long-term" and "debt" but is *not* the "capital lease obligations" row.
    """
    # 1️⃣  First, look for the cleanest match – one that literally starts with the
    #     phrase "long-term debt" (case-insensitive).
    for category in list_obligation_categories():
        if category.lower().startswith("long-term debt"):
            return category

    # 2️⃣  Fallback heuristic (should not be needed but kept for robustness).
    for category in list_obligation_categories():
        lower = category.lower()
        if ("long-term" in lower and "debt" in lower) and not lower.startswith(
            "capital lease"
        ):
            return category

    raise ValueError("Long-term debt category not found in database.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to file where the answer will be written"
    )
    args = parser.parse_args()

    # Step 1 – identify the correct obligation category.
    debt_category = locate_long_term_debt_category()

    # Step 2 – retrieve the numeric values needed for the computation.
    total_payments = get_total_payments(debt_category)
    payments_after_2024 = get_payments_due_after_2024(debt_category)

    # Step 3 – compute the percentage (two-decimal precision).
    percentage = round((payments_after_2024 / total_payments) * 100, 2)

    # Step 4 – write the final answer.
    with open(args.output, "w") as f_out:
        f_out.write(f"{percentage:.2f}%")


if __name__ == "__main__":
    main()
