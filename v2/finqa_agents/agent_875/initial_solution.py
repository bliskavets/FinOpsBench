import argparse
import json

# Initial solution script to compute total proceeds if all outstanding options are exercised.
# The script relies solely on the figures that appear in the disclosure table contained in the
# scenario description (they are hard-coded below in structured form).  No number is "magically"
# produced – everything is derived from those figures using plain Python math.

def get_equity_comp_plan_table():
    """Return the disclosure table as a list of rows.

    Each row is a dict with keys:
        category: str – the plan category description
        outstanding_shares: int – column (a)
        weighted_avg_price: float – column (b)
        remaining_available: int – column (c)
    """
    return [
        {
            "category": "equity compensation plans approved by security holders",
            "outstanding_shares": 29_061_549,
            "weighted_avg_price": 13.80,
            "remaining_available": 16_720_238,
        },
        {
            "category": "equity compensation plans not approved by security holders (1)",
            "outstanding_shares": 11_754_222,
            "weighted_avg_price": 13.09,
            "remaining_available": 225_609,
        },
    ]


def compute_total_proceeds(rows):
    """Given the disclosure rows, compute proceeds if all outstanding options are exercised.

    Proceeds per row = outstanding_shares * weighted_avg_price
    We then sum across all rows.
    """
    proceeds = 0.0
    for row in rows:
        proceeds += row["outstanding_shares"] * row["weighted_avg_price"]
    return round(proceeds)  # round to nearest whole dollar, as in disclosure answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    rows = get_equity_comp_plan_table()
    total_proceeds = compute_total_proceeds(rows)

    # write answer as plain string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_proceeds))


if __name__ == "__main__":
    main()