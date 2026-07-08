import argparse

from tools_augmented import (
    list_obligation_categories,
    get_categories_by_type,
    describe_payment_period,
    list_payment_periods,
    get_payment_amount,
)


def locate_long_term_debt_category() -> str:
    """Heuristic search for the disclosure row representing *long-term debt*.

    Strategy hierarchy (robust against the decoy rows introduced in the
    augmented DB):
    1. Limit the search space to categories whose *obligation_type* == "debt"
       via the helper `get_categories_by_type`.  This automatically discards
       operating-lease / purchase rows, etc.
    2. From that subset, prefer names that explicitly contain the token
       "long-term" (case-insensitive).  That excludes the decoy
       "short-term borrowings".
    3. If more than one candidate remains (e.g. the disclosure might also
       include interest-payment rows), pick the one *without* the word
       "interest" in it.
    """

    debt_categories = get_categories_by_type("debt")

    # 1️⃣  Keep only rows whose name signals long-term horizon.
    long_term_like = [c for c in debt_categories if "long-term" in c.lower()]
    if not long_term_like:
        raise ValueError("No long-term debt category found in DB (step 1).")

    # 2️⃣  Eliminate rows that talk about *interest* rather than principal.
    principal_only = [c for c in long_term_like if "interest" not in c.lower()]
    if principal_only:
        return principal_only[0]  # Should be unique in the provided dataset

    # Fallback – just return the first long-term-looking row.
    return long_term_like[0]


def identify_after_2024_period() -> str:
    """Locate the canonical period bucket corresponding to payments after FY-2024.

    The synthetic DB stores the exact bucket under the label "after_2024" but
    we derive it programmatically so that the solver does not hard-code any
    period names.
    """

    for label in list_payment_periods():
        if label.lower() == "total":
            continue  # Skip the aggregate bucket
        meta = describe_payment_period(label)
        start_fy, end_fy = meta["start_fy"], meta["end_fy"]
        if start_fy and start_fy >= 2025 and end_fy is None:
            return label

    raise ValueError("Period covering *after 2024* not found in DB.")


def compute_deferred_percentage():
    """Return the % of long-term-debt payments that are deferred beyond 2024."""

    category = locate_long_term_debt_category()

    # Determine the relevant period labels (total + after-2024 bucket)
    total_label = "total"  # Always present in the schema
    after_label = identify_after_2024_period()

    total_amount = get_payment_amount(category, total_label)
    deferred_amount = get_payment_amount(category, after_label)

    percentage = round((deferred_amount / total_amount) * 100, 2)
    return percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Destination file for the answer")
    args = parser.parse_args()

    pct = compute_deferred_percentage()
    with open(args.output, "w") as f_out:
        f_out.write(f"{pct:.2f}%")


if __name__ == "__main__":
    main()
