import argparse
from tools_augmented import (
    list_maturity_labels,
    get_maturity_amount,
    list_debt_categories,
    list_metrics_for_category,
    get_debt_amount,
    compute_percentage,
)

"""correct_plan_augmented.py
This script demonstrates a reference (oracle) solution that only interacts with
high-level tools exposed in *tools_augmented.py*.  The logic purposefully walks
through several discovery steps so that every core tool is exercised – mirroring
how a capable autonomous agent would have to reason about the environment.

Objective (as stated in the scenario):
    What percentage of total maturities makes up senior notes payable and other
    debt?
Expected final answer: 99.6%
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _locate_total_maturities() -> int:
    """Return the numeric amount for the label 'total_maturities'."""
    # 1) Discover every label present in the maturity schedule table.
    labels = list_maturity_labels()

    # 2) Identify the one corresponding to *total maturities* (case-insensitive).
    target = None
    for lbl in labels:
        if lbl.lower().replace(" ", "_") == "total_maturities":
            target = lbl
            break

    if target is None:
        raise RuntimeError("Could not locate the 'total maturities' row in DB.")

    # 3) Fetch its numeric amount.
    amount = get_maturity_amount(target)
    if amount is None:
        raise RuntimeError("No amount stored for the located total maturities label.")
    return amount


def _locate_senior_notes_total() -> int:
    """Return the *total* metric for the category 'Senior Notes Payable and Other Debt'."""
    # 1) Enumerate every debt category available.
    categories = list_debt_categories()

    # 2) Find the exact category name (case-insensitive match on all words).
    senior_cat = None
    target_normalised = "senior_notes_payable_and_other_debt"
    for cat in categories:
        if cat.lower().replace(" ", "_") == target_normalised:
            senior_cat = cat
            break

    if senior_cat is None:
        raise RuntimeError("Could not locate the senior notes debt category.")

    # 3) Double-check which metrics exist for that category – we expect 'total'.
    metrics = list_metrics_for_category(senior_cat)
    if "total" not in metrics:
        raise RuntimeError("Debt category found but missing required 'total' metric.")

    # 4) Retrieve the amount for the chosen metric.
    amount = get_debt_amount(senior_cat, metric="total")
    if amount is None:
        raise RuntimeError("Could not fetch amount for senior notes total metric.")
    return amount


def derive_answer() -> str:
    """Compute the final percentage answer string (e.g., '99.6%')."""
    total_maturities = _locate_total_maturities()
    senior_notes_total = _locate_senior_notes_total()

    # The question asks: what percentage of total maturities makes up senior notes
    # payable and other debt?  That translates to:
    #     percentage = (total_maturities / senior_notes_total) * 100
    return compute_percentage(total_maturities, senior_notes_total, decimals=1)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Oracle solution using augmented tools to obtain the answer"
    )
    parser.add_argument("--output", required=True, help="Path to write the answer string")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
