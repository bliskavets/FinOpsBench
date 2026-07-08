import argparse


def compute_percentage_decline(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Return percentage decline from old_value to new_value formatted as string with % sign."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    decline = (old_value - new_value) / old_value * 100
    # round to desired decimals and format
    decline_rounded = round(decline, decimals)
    return f"{decline_rounded:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage decline in weighted-average estimated fair values of stock options granted from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Data extracted from the scenario description
    weighted_avg_fair_values = {
        2010: 5.28,
        2011: 5.35,
        2012: 4.77,
    }

    decline = compute_percentage_decline(weighted_avg_fair_values[2011], weighted_avg_fair_values[2012])

    # Write the result into the requested output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(decline)


if __name__ == "__main__":
    main()