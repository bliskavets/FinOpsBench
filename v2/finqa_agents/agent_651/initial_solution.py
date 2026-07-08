import argparse


def calculate_percent_change(old_value: float, new_value: float, precision: int = 1) -> float:
    """Return percent change from old_value to new_value rounded to the given precision."""
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percent change")
    percent_change = ((new_value - old_value) / old_value) * 100
    # round to the required precision so that 68.75 becomes 68.8
    return round(percent_change, precision)


def main(output_path: str):
    """Compute the percent change in average daily earnings at risk (de@r) from 2001 to 2002."""

    # The relevant data is provided in the scenario's table. We reproduce the necessary
    # numbers directly in code so they can be manipulated programmatically rather than
    # copying the final answer.
    #
    # | Year | Average de@r (million $) |
    # |------|-------------------------|
    # | 2001 | 6.4                     |
    # | 2002 | 10.8                    |
    
    average_dear_2001 = 6.4  # million $
    average_dear_2002 = 10.8  # million $

    percent_change = calculate_percent_change(average_dear_2001, average_dear_2002, precision=1)

    # Write the answer as a string with a percent sign, matching the expected format
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"{percent_change}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percent change in average de@r from 2001 to 2002.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
