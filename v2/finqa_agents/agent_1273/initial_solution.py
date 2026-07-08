import argparse
import re
import sys
from pathlib import Path

SCENARIO_TEXT = """
insurance arrangement .
as a result of the adoption of this new guidance , the company recorded a liability representing the actuarial present value of the future death benefits as of the employees 2019 expected retirement date of $ 45 million with the offset reflected as a cumulative-effect adjustment to january 1 , 2008 retained earnings and accumulated other comprehensive income ( loss ) in the amounts of $ 4 million and $ 41 million , respectively , in the company 2019s consolidated statement of stockholders 2019 equity .
it is currently expected that minimal , if any , further cash payments will be required to fund these policies .
[...]
for the years ended december 31 , 2009 , 2008 and 2007 , employees purchased 29.4 million , 18.9 million and 10.2 million shares , respectively , at purchase prices of $ 3.60 and $ 3.68 , $ 7.91 and $ 6.07 , and $ 14.93 and $ 15.02 , respectively .
[...]
"""

# Regular expression to capture the three purchased share numbers (order: 2009, 2008, 2007)
PURCHASE_REGEX = re.compile(
    r"employees purchased\s+([0-9]+(?:\.[0-9]+)?)\s+million\s*,\s*([0-9]+(?:\.[0-9]+)?)\s+million\s*and\s*([0-9]+(?:\.[0-9]+)?)\s+million",
    re.IGNORECASE | re.DOTALL,
)

def extract_purchased_numbers(text: str):
    """Return purchased share counts for 2009 and 2008 in millions as floats."""
    match = PURCHASE_REGEX.search(text)
    if not match:
        raise ValueError("Could not find purchased share numbers in scenario text")
    # According to the narrative, order is 2009, 2008, 2007
    purchased_2009 = float(match.group(1))
    purchased_2008 = float(match.group(2))
    return purchased_2009, purchased_2008


def compute_percent_change(new: float, old: float) -> float:
    """Compute percent change from old to new as a percentage rounded to whole number."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percent change")
    change = (new - old) / old * 100
    # Round to nearest whole number (as in expected answer 56%)
    return round(change)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()

    purchased_2009, purchased_2008 = extract_purchased_numbers(SCENARIO_TEXT)
    percent_change = compute_percent_change(purchased_2009, purchased_2008)

    answer = f"{percent_change}%"

    # Write answer to output file
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
