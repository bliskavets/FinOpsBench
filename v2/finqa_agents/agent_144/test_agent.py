import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# Ensure the augmented synthetic database exists before executing any tests.
# ---------------------------------------------------------------------------
import synthetic_db_generator_augmented  # noqa: F401 – side-effect: creates DB

synthetic_db_generator_augmented.main()

# ---------------------------------------------------------------------------
# Reference (ground-truth) computation from the canonical solution
# ---------------------------------------------------------------------------
import correct_plan_augmented  # noqa: E402, after DB exists

# ---------------------------------------------------------------------------
# We will *re-derive* the answer *independently* through the public toolbox
# (tools_augmented) – mimicking how a capable agent could solve the task.  The
# result will then be compared to the ground-truth answer.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_income_statement_items,
    list_tax_items,
    get_tax_item_components,
    sum_amounts,
    compute_ratio_percentage,
)


def compute_answer_via_toolbox() -> str:
    """Derive the sought percentage using ONLY the public toolbox functions."""

    # 1️⃣  Denominator – GAAP non-operating income (expense) for 2013
    nonop_items = list_income_statement_items(year=2013, category="nonoperating")
    gaap_nonop = next(
        (amt for name, amt in nonop_items if name.lower() == "nonoperating_income_gaap"),
        None,
    )
    if gaap_nonop is None:
        raise RuntimeError("GAAP non-operating income (expense) for 2013 not found.")

    # 2️⃣  Numerator – tax benefit associated with the charitable contribution
    tax_items = list_tax_items(year=2013)
    charitable_ids = [tid for tid, desc in tax_items if "charitable" in desc.lower()]
    if not charitable_ids:
        raise RuntimeError("No charitable tax item found for 2013.")

    benefit_amts = []
    for tid in charitable_ids:
        comps = get_tax_item_components(tax_item_id=tid, component_type="benefit")
        benefit_amts.extend([amt for _ctype, amt in comps])

    tax_benefit = sum_amounts(benefit_amts)

    # 3️⃣  Percentage
    return compute_ratio_percentage(tax_benefit, gaap_nonop)


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Validate that toolbox can reproduce the canonical answer.")
    parser.add_argument(
        "--output",
        default="test_result.txt",  # Provide a sensible default so the script
        help="File where 1 (pass) or 0 (fail) will be written.",
    )
    args = parser.parse_args()

    # Ground-truth answer via the reference plan
    expected_answer = compute_ratio_percentage(
        correct_plan_augmented.pick_charitable_tax_benefit_2013(),
        correct_plan_augmented.pick_gaap_nonoperating_income_2013(),
    )

    # Answer obtained solely through the public toolbox
    derived_answer = compute_answer_via_toolbox()

    result = 1 if derived_answer.strip() == expected_answer.strip() else 0
    Path(args.output).write_text(str(result))


if __name__ == "__main__":
    main()
