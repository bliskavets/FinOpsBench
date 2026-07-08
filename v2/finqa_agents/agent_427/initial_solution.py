import re
import argparse
import json

SCENARIO = """
transportation and storage costs incurred under these agreements totaled $ 140.5 million , $ 135.1 million and $ 137.7 million for the years ended december 31 , 2017 , 2016 and 2015 , respectively .
"""

def extract_costs(text: str):
    """Extract all monetary figures (in millions) that appear after a dollar sign and
    before the word million.
    Returns a list of floats.
    """
    # pattern: dollar sign, optional space, number (can have decimal), space, million (case-insensitive)
    pattern = re.compile(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*million", re.IGNORECASE)
    matches = pattern.findall(text)
    return [float(m) for m in matches]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    costs = extract_costs(SCENARIO)

    # The question refers to the totals for 2017, 2016, 2015 respectively. We expect exactly 3 numbers.
    if len(costs) < 3:
        raise ValueError("Could not find the three required cost figures in the scenario text.")

    total_cost = round(sum(costs[:3]), 1)  # Keep one decimal as per example (413.3)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_cost))

if __name__ == "__main__":
    main()