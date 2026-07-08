import argparse


def compute_percentage_change(old, new):
    """Compute percentage change from old to new, returned as integer percentage."""
    if old == 0:
        raise ValueError("Old value is zero, cannot compute percentage change.")
    change = (new - old) / old * 100
    # Round to the nearest whole number to match reporting convention
    return round(change)


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in revenues between 2001 and 2002.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Revenues extracted from the provided table (in millions)
    revenues_by_year = {
        2002: 2832,
        2001: 6147,
        2000: 6241,
    }

    revenue_2001 = revenues_by_year[2001]
    revenue_2002 = revenues_by_year[2002]

    pct_change = compute_percentage_change(revenue_2001, revenue_2002)

    # Format as a percentage string with sign
    answer = f"{pct_change}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()