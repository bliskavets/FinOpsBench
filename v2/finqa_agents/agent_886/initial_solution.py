import re
import argparse
import sys

SCENARIO_TEXT = """
capital expenditures increased $ 17 million to $ 81 million from $ 64 million for 2017 and 2016 , respectively , primarily related to improvements to our information technology systems .
capital expenditures decreased $ 26 million to $ 64 million from $ 90 million for 2016 and 2015 , respectively , primarily due to spending for our new office location in 2015 .
"""

def extract_capex_amounts(text: str):
    """Parse the scenario narrative and return a mapping {year:int -> capex:int}"""
    amounts = {}
    # Regex to capture patterns like: to $ 81 million from $ 64 million for 2017 and 2016
    pattern = re.compile(
        r"to\s+\$\s*(\d+)\s+million\s+from\s+\$\s*(\d+)\s+million\s+for\s+(\d{4})\s+and\s+(\d{4})",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        val1 = int(match.group(1))  # value corresponding to first year
        val2 = int(match.group(2))  # value corresponding to second year
        year1 = int(match.group(3))
        year2 = int(match.group(4))
        amounts[year1] = val1
        amounts[year2] = val2
    return amounts

def compute_average_capex_for_years(amounts, years):
    values = [amounts[year] for year in years]
    return sum(values) // len(values)  # integer division expected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    amounts = extract_capex_amounts(SCENARIO_TEXT)
    target_years = [2016, 2015]

    if not all(year in amounts for year in target_years):
        print("Required years not found in extracted data", file=sys.stderr)
        sys.exit(1)

    average_capex = compute_average_capex_for_years(amounts, target_years)

    with open(args.output, "w") as f:
        f.write(str(average_capex))

if __name__ == "__main__":
    main()