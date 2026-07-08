import argparse
from pathlib import Path

from tools_augmented import (
    get_net_revenue,
    get_variance_component_id,
    get_variance_amount_by_id,
    compute_difference,
    compute_percentage,
)


def solve() -> str:
    """Compute the answer using the multi-hop augmented toolset."""

    # 1. Net revenues for the two comparison years.
    rev_2006 = get_net_revenue(2006)
    rev_2007 = get_net_revenue(2007)

    # 2. Total change in net revenue between the years.
    net_change = compute_difference(rev_2007, rev_2006)

    # 3. Locate the internal id for the "fuel recovery" variance component.
    fuel_comp_id = get_variance_component_id("fuel recovery")

    # 4. Retrieve that component's variance amount for 2006 → 2007.
    fuel_variance = get_variance_amount_by_id(fuel_comp_id, 2006, 2007)

    # 5. Calculate what percent this variance represents of the overall change.
    pct_val = compute_percentage(fuel_variance, net_change)

    # 6. Round to nearest whole number and format.
    answer = f"{round(pct_val)}%"  # "109%"
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    result = solve()

    Path(args.output).write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
