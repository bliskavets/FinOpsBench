import argparse


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return percentage change from old_value to new_value."""
    if old_value == 0:
        raise ValueError("Old value cannot be zero when calculating percentage change.")
    return ((new_value - old_value) / old_value) * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Data extracted from the table in the scenario description.
    # Table column: ending allowance balance (in millions)
    allowance_balances = {
        2005: 46,
        2006: 52,
        2007: 47,
    }

    # Calculate percentage change from 2006 to 2007.
    pct_change = calculate_percentage_change(allowance_balances[2006], allowance_balances[2007])

    # Round to nearest whole percent for reporting purposes.
    pct_change_rounded = round(pct_change)

    # Format the answer as required.
    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    # Write the result to the specified output path.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
