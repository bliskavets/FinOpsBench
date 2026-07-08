import argparse


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return percentage change from old_value to new_value."""
    if old_value == 0:
        raise ValueError("Old value cannot be zero when calculating percentage change.")
    return (new_value - old_value) / old_value * 100


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in weighted average shares outstanding for diluted EPS from 2007 to 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Extracted values from the table provided in the scenario description
    # Table row: "weighted average shares outstanding for diluted net earnings per share"
    data = {
        2006: 245.4,
        2007: 237.5,
        2008: 228.3,
    }

    percent_change = calculate_percentage_change(data[2007], data[2008])

    # Round to the nearest whole percent as the desired answer format is an integer percentage with a sign.
    rounded_percent = round(percent_change)

    # Format with sign and percent symbol as in the example answer ("-4%")
    answer = f"{rounded_percent}%" if rounded_percent >= 0 else f"{rounded_percent}%"  # retains the negative sign automatically

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()