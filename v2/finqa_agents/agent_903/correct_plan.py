import argparse
from tools import (
    get_operating_lease_amount_for_year,
    get_total_minimum_operating_lease_payments,
)


def compute_current_operating_lease_liability_portion() -> str:
    """Return the percentage of 2009 operating-lease obligations that are
    classified as *current* liabilities.

    According to standard disclosure practice, the amount falling due in the
    next fiscal year (labelled "2010" in the maturity schedule) represents the
    current portion.  The ratio of that amount to *total minimum lease
    payments* gives the required percentage.
    """
    current_due_mn = get_operating_lease_amount_for_year("2010")
    total_min_mn = get_total_minimum_operating_lease_payments()

    # Protect against division by zero, although the synthetic DB guarantees a
    # positive total.
    if total_min_mn == 0:
        raise ValueError("Total minimum lease payments reported as zero – cannot compute ratio.")

    ratio_pct = current_due_mn / total_min_mn * 100
    # Format with one decimal place to match the expected presentation (e.g., "10.8%")
    return f"{ratio_pct:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the portion of 2009 operating leases that are current liabilities.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer should be written")
    args = parser.parse_args()

    answer = compute_current_operating_lease_liability_portion()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()