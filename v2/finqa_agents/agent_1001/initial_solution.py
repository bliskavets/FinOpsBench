import argparse


def compute_percentage_change(initial_value: int, final_value: int, precision: int = 1) -> str:
    """Compute percentage change between two numbers and return as string with a trailing % sign.

    The percentage is rounded to `precision` decimal places.
    """
    change = (final_value - initial_value) / initial_value * 100
    change_rounded = round(change, precision)
    # Format with the desired number of decimals exactly as rounding produced
    formatted = ("{:+." + str(precision) + "f}%").format(change_rounded)
    # The example answer does not keep the plus sign for negative numbers, remove it
    if formatted.startswith('+'):
        formatted = formatted[1:]
    return formatted


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in outstanding stock options from 2005 to 2008.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Values taken from the provided table in the scenario description
    outstanding_2005 = 12_643_761  # options outstanding December 31, 2005
    outstanding_2008 = 9_923_563   # options outstanding December 31, 2008

    answer = compute_percentage_change(outstanding_2005, outstanding_2008)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()