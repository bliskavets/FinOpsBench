import argparse
from tools_augmented import (
    get_yearly_repurchase_total,
    get_quarter_months,
    get_monthly_repurchase_shares,
)


def compute_q4_percentage(year: int) -> str:
    """Compute percentage of annual repurchases executed during Q4.

    Steps (multi-hop):
    1. Retrieve the set of months that form fiscal Q4 via `get_quarter_months`.
    2. For each of those months fetch the repurchased shares with
       `get_monthly_repurchase_shares` and sum them.
    3. Fetch the annual total using `get_yearly_repurchase_total`.
    4. Derive the percentage and format with one-decimal precision.
    """
    # Hop 1 – which months constitute Q4?
    q4_months = get_quarter_months(4)  # -> [10, 11, 12]

    # Hop 2 – accumulate monthly repurchase figures
    q4_total = sum(get_monthly_repurchase_shares(year, m) for m in q4_months)

    # Hop 3 – obtain yearly total
    yearly_total = get_yearly_repurchase_total(year)

    # Hop 4 – compute % and format
    pct = round(q4_total / yearly_total * 100, 1)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Calculate Q4 repurchase percentage (augmented plan)")
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    answer = compute_q4_percentage(2014)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
