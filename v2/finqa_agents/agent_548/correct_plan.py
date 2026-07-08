import argparse

from tools import (
    list_available_lease_labels,
    get_yearly_lease_amounts,
    get_total_minimum_lease_payments,
)


def solve() -> str:
    """Compute the required percentage using only the public tools.

    Logic steps (all implemented with tools):
    1. Discover what labels exist so we know the canonical keys.  (Not strictly
       required for the mathematics, but demonstrates typical multi-hop agent
       behaviour).
    2. Pull the operating & capital figures for the 2009 row.
    3. Pull the grand-total minimum lease payments (operating + capital).
    4. Combine and compute the percentage, rounded to one decimal place.
    """

    # Step 1 – discover labels (sanity-check presence, mimics agent exploration)
    labels = list_available_lease_labels()
    if "2009" not in labels or "total_minimum_lease_payments" not in labels:
        raise RuntimeError("Required data not present in the synthetic DB – cannot continue.")

    # Step 2 – detailed amounts for the single year 2009
    payments_2009 = get_yearly_lease_amounts("2009")
    op_2009 = payments_2009["operating"] or 0.0
    cap_2009 = payments_2009["capital"] or 0.0
    sum_2009 = op_2009 + cap_2009

    # Step 3 – aggregate total of minimum lease payments
    total_min_payments = get_total_minimum_lease_payments("both")

    # Step 4 – compute percentage and format
    percentage = sum_2009 / total_min_payments * 100.0
    return f"{percentage:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan that uses the public tool layer to answer the lease-percentage question.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = solve()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
