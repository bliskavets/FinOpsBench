import argparse
import re

SCENARIO_TEXT = """
|year|gallons hedged|weighted average contractprice per gallon|
|-|-|-|
|2014|27000000|$ 3.81|
|2015|18000000|3.74|
|2016|12000000|3.68|
"""

def extract_gallons(text):
    """Parse the table embedded in the scenario text and return a dict year->gallons"""
    pattern = r"\|(\d{4})\|(\d+)\|"
    matches = re.findall(pattern, text)
    gallons_by_year = {}
    for year, gallons in matches:
        gallons_by_year[int(year)] = int(gallons)
    return gallons_by_year


def compute_ratio(gallons_by_year, year_numerator, year_denominator):
    num = gallons_by_year[year_numerator]
    den = gallons_by_year[year_denominator]
    return num / den


def main():
    parser = argparse.ArgumentParser(description="Compute ratio of gallons hedged 2014 to 2016.")
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    gallons = extract_gallons(SCENARIO_TEXT)
    ratio = compute_ratio(gallons, 2014, 2016)
    # Use standard float representation; ensure minimal formatting similar to given answer (2.25)
    answer = str(round(ratio, 2)) if ratio % 1 else str(int(ratio))

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()