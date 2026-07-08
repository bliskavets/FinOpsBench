import argparse
import re

def parse_value(value_str: str) -> float:
    """Convert a table cell like "$ 265.06" to float 265.06"""
    # remove dollar sign, commas, spaces
    cleaned = value_str.replace("$", "").replace(",", "").strip()
    return float(cleaned)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Embedded representation of the relevant part of the table for Edwards Lifesciences
    table_row = {
        "2012": "$ 127.54",
        "2013": "$ 93.01",
        "2014": "$ 180.17",
        "2015": "$ 223.42",
        "2016": "$ 265.06",
    }

    # According to the scenario description, the comparison starts with an initial $100 at the end of 2011.
    starting_investment = 100.0

    # We need the 2016 cumulative value for Edwards Lifesciences
    value_2016 = parse_value(table_row["2016"])

    # percentage cumulative total return over the five-year period
    cumulative_return_pct = round(((value_2016 - starting_investment) / starting_investment) * 100)

    # format as required (e.g., "165%")
    answer = f"{int(cumulative_return_pct)}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
