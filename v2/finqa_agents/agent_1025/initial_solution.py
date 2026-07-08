import argparse

def calculate_percentage_change(value_new, value_old):
    """Calculate percentage change from old to new value, rounded to nearest whole number."""
    if value_old == 0:
        raise ValueError("Old value is zero, cannot compute percentage change.")
    change = (value_new - value_old) / value_old * 100
    # The narrative answer in the disclosure is presented as a whole percentage ("2%"),
    # so we round to the nearest whole number.
    return f"{round(change)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in net cash from operating activities from 2011 to 2012.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Data extracted from the provided table (amounts in millions)
    net_cash_operating_activities = {
        2012: 7216,
        2011: 7073,
    }

    answer = calculate_percentage_change(
        net_cash_operating_activities[2012],
        net_cash_operating_activities[2011],
    )

    # Write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also print to stdout for convenience when running manually
    print(answer)


if __name__ == "__main__":
    main()
