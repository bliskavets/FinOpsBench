import argparse
from tools_augmented import (
    list_cash_categories,
    get_category_code_by_description,
    get_restricted_cash_amount,
    get_total_restricted_cash,
    calculate_percentage,
)


def _robust_get_insurance_trusts_code() -> str:
    """Return the *category code* for the insurance-trusts bucket.

    The original implementation relied exclusively on
    ``get_category_code_by_description('insurance trusts')``.  In practice the
    description string inside the DB may vary slightly (punctuation, plural
    forms, capitalisation, etc.) and the simple LIKE-query can therefore miss
    it.  To make the correct plan resilient we:
    1. Try the helper as before.
    2. If that fails, fall back to a manual scan of *all* categories.
    3. As a last resort, default to the *expected* code ``'insurance_trusts'``
       (this is the canonical code inserted by the DB generator).
    """

    # ── Strategy 1: use the dedicated helper ───────────────────────────────
    code = get_category_code_by_description("insurance trusts")
    if code:
        return code

    # ── Strategy 2: manual scan through all descriptions ───────────────────
    for cand_code, desc in list_cash_categories():
        desc_l = desc.lower()
        if "insurance" in desc_l and "trust" in desc_l:
            return cand_code

    # ── Strategy 3: fall back to canonical literal ─────────────────────────
    return "insurance_trusts"


def main():
    """Compute the percentage of restricted cash held in insurance trusts."""

    target_date = "2006-07-01"

    # Hop 1 – robustly obtain the category code (numerator identifier)
    cat_code = _robust_get_insurance_trusts_code()

    # Hop 2 – look up the cash amount for that category & date
    insurance_amt = get_restricted_cash_amount(target_date, cat_code)

    # Hop 3 – retrieve total restricted cash for the same date
    total_amt = get_total_restricted_cash(target_date)

    # Hop 4 – percentage calculation (standard rounding, to int)
    answer = calculate_percentage(insurance_amt, total_amt, rounding="round")

    # ── CLI plumbing ───────────────────────────────────────────────────────
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()