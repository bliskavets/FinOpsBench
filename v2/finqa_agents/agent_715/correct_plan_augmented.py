import argparse

from tools_augmented import (
    get_personal_injury_expense_components,
    get_personal_injury_liability_components,
    sum_amounts,
    thousands_to_millions,
    compute_ratio,
)


def solve() -> str:
    """Compute the ratio of accrued liabilities to actual expenses for 2006.

    The augmented database stores monetary values in *thousands* of USD and
    splits both expenses and liabilities into multiple line-items.  The steps
    are therefore:
        1. Retrieve every 2006 expense component and sum → total (thousands).
        2. Convert that total into *millions*.
        3. Do the same for liability components.
        4. Compute the ratio and format to two decimals.
    """
    # ──────────────────────────────────────────────────────────────────────
    #  Expense side – gather, sum, convert to millions
    # ──────────────────────────────────────────────────────────────────────
    exp_components_2006 = get_personal_injury_expense_components(2006)
    total_exp_thousands = sum_amounts(exp_components_2006)
    total_exp_millions = thousands_to_millions(total_exp_thousands)

    # ──────────────────────────────────────────────────────────────────────
    #  Liability side – gather, sum, convert to millions
    # ──────────────────────────────────────────────────────────────────────
    liab_components_2006 = get_personal_injury_liability_components(2006)
    total_liab_thousands = sum_amounts(liab_components_2006)
    total_liab_millions = thousands_to_millions(total_liab_thousands)

    # ──────────────────────────────────────────────────────────────────────
    #  Compute ratio (liabilities / expenses)
    # ──────────────────────────────────────────────────────────────────────
    ratio_2006 = compute_ratio(total_liab_millions, total_exp_millions, decimals=2)

    return f"{ratio_2006:.2f}"


# =============================================================================
#  CLI entry-point                                                            #
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2006 ratio of accrued liabilities to actual expenses using augmented tools.",
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
