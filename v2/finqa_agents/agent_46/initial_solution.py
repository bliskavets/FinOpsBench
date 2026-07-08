import argparse
import re
import sys

# Scenario description taken from the prompt (excluding the data table)
SCENARIO_DESCRIPTION = """
under the terms of the ansys , inc .
long-term incentive plan , in the first quarter of 2012 , 2011 and 2010 , the company granted 100000 , 92500 and 80500 performance-based restricted stock units , respectively .
vesting of the full award or a portion thereof is based on the company 2019s performance as measured by total shareholder return relative to the median percentage appreciation of the nasdaq composite index over a specified measurement period , subject to each participant 2019s continued employment with the company through the conclusion of the measurement period .
... (text truncated for brevity in this script) ...
"""

def extract_granted_units(text: str):
    """Extract the three numbers of granted units from the scenario description."""
    # The phrase we are looking for is of the form:
    # "granted 100000 , 92500 and 80500 performance-based restricted stock units"
    pattern = re.compile(r"granted\s+([\d,]+)\s*,\s*([\d,]+)\s*and\s*([\d,]+)\s+performance-based restricted stock units", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find granted units in the scenario description")
    # Remove any commas that might appear as thousand separators and convert to int
    numbers = [int(num.replace(',', '')) for num in match.groups()]
    return numbers  # list of three integers


def compute_average(nums):
    return sum(nums) // len(nums)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    granted_numbers = extract_granted_units(SCENARIO_DESCRIPTION)
    average_units = compute_average(granted_numbers)

    # Write the answer as a string
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(average_units))


if __name__ == "__main__":
    main()