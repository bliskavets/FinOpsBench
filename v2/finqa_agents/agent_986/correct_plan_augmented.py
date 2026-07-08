import argparse
from pathlib import Path

# Import augmented toolset
from tools_augmented import (
    resolve_category_alias,
    get_total_for_category,
    get_grand_contractual_total,
    compute_ratio,
    ratio_to_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of purchase obligations in total contractual payments using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # STEP-1  Resolve an alias to the canonical category name.
    # --------------------------------------------------------------
    # We intentionally use the shorter alias "purchase" to show that
    # the reasoning path goes through the alias-resolution helper.
    canonical_name = resolve_category_alias("purchase")  # -> "purchase obligations"

    # --------------------------------------------------------------
    # STEP-2  Obtain the required raw amounts via data-access tools.
    # --------------------------------------------------------------
    purchase_total = get_total_for_category(canonical_name)
    overall_total = get_grand_contractual_total()

    # --------------------------------------------------------------
    # STEP-3  Transform numbers → ratio → percentage.
    # --------------------------------------------------------------
    ratio = compute_ratio(purchase_total, overall_total)
    pct_value = ratio_to_percentage(ratio, digits=1)

    answer = f"{pct_value}%"  # e.g. "44.7%"

    # --------------------------------------------------------------
    # Persist answer so that the evaluation harness can verify output.
    # --------------------------------------------------------------
    Path(args.output).write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    main()
