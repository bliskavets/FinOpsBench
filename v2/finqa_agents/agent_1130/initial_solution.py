import argparse


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Return percentage change from old_value to new_value rounded to one decimal."""
    if old_value == 0:
        raise ValueError("Old value cannot be zero for percentage change calculation.")
    change = old_value - new_value  # decrease amount
    percent_change = (change / old_value) * 100
    # We want the absolute magnitude of the change expressed as a percent
    return round(percent_change, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    # Extracted from the provided table in the scenario description
    risk_free_rates = {
        2009: 2.5,  # in percent
        2008: 3.2,
    }

    percent_change = calculate_percentage_change(risk_free_rates[2008], risk_free_rates[2009])

    answer = f"{percent_change}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()