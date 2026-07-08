import argparse

from tools_augmented import (
    list_available_segments,
    get_metric_value,
    add_numbers,
    calculate_percentage,
)


def find_consolidated_segment(seg_names):
    """Return the exact segment name that represents company-wide results.
    We expect one of the names to contain the word "consolidated" (case-insensitive).
    """
    for name in seg_names:
        if "consolidated" in name.lower():
            return name
    raise ValueError("No consolidated segment found in segment list")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2013 effective tax rate using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Identify the relevant segment that aggregates company performance
    # ------------------------------------------------------------------
    segments = list_available_segments()  # e.g., ["Asia", "Consolidated", "Europe", ...]
    consolidated_seg = find_consolidated_segment(segments)

    # ------------------------------------------------------------------
    # 2) Retrieve the two required metrics for fiscal year 2013
    # ------------------------------------------------------------------
    year = 2013
    net_income = get_metric_value(consolidated_seg, year, "net_income")
    tax_expense = get_metric_value(consolidated_seg, year, "income_tax_expense")

    # ------------------------------------------------------------------
    # 3) Calculate pre-tax income and the effective tax rate
    # ------------------------------------------------------------------
    pretax_income = add_numbers(net_income, tax_expense)  # Net + Tax
    eff_tax_rate_pct = calculate_percentage(tax_expense, pretax_income)

    # ------------------------------------------------------------------
    # 4) Format answer to one decimal place followed by the percent sign
    # ------------------------------------------------------------------
    answer = f"{eff_tax_rate_pct:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
