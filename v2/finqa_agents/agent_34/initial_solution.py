import argparse
import json

def calculate_growth(value_2014: float, value_2015: float) -> str:
    """Return percentage growth rounded to one decimal place with a percent sign"""
    growth = (value_2015 - value_2014) / value_2014 * 100
    # Round to one decimal place as in the expected answer
    growth_rounded = round(growth, 1)
    # Format with one decimal and a percent sign
    return f"{growth_rounded}%"


def main(output_path: str):
    # Re-create the relevant slice of the table from the scenario.
    # The agent will not have access to it later, but for the initial solution
    # we need the real data to compute the correct answer.
    table = {
        2010: 100.00,
        2011: 117.06,
        2012: 155.27,
        2013: 290.93,
        2014: 285.37,
        2015: 319.10,
    }

    value_2014 = table[2014]
    value_2015 = table[2015]

    answer = calculate_growth(value_2014, value_2015)

    # Write the answer to the specified output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute growth percentage for The Priceline Group Inc. from 2014 to 2015.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")

    args = parser.parse_args()
    main(args.output)