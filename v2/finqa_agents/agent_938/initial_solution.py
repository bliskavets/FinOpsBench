import argparse
import re
from decimal import Decimal, ROUND_HALF_UP

# Scenario description including the table (the agent will *not* see this, but the
# initial solution is allowed to rely on the real table to compute the benchmark
# answer).
SCENARIO_TEXT = """
eog resources , inc .
supplemental information to consolidated financial statements ( continued ) capitalized costs relating to oil and gas producing activities .
the following table sets forth the capitalized costs relating to eog's crude oil and natural gas producing activities at december 31 , 2018 and 2017: .

----
Table:

||2018|2017|
|-|-|-|
|proved properties|$ 53624809|$ 48845672|
|unproved properties|3705207|3710069|
|total|57330016|52555741|
|accumulated depreciation depletion and amortization|-31674085 ( 31674085 )|-29191247 ( 29191247 )|
|net capitalized costs|$ 25655931|$ 23364494|
----

costs incurred in oil and gas property acquisition , exploration and development activities .
the acquisition , exploration and development costs disclosed in the following tables are in accordance with definitions in the extractive industries - oil and gas topic of the accounting standards codification ( asc ) .
acquisition costs include costs incurred to purchase , lease or otherwise acquire property .
exploration costs include additions to exploratory wells , including those in progress , and exploration expenses .
development costs include additions to production facilities and equipment and additions to development wells , including those in progress. .
"""


def extract_net_capitalized_costs(table_text: str):
    """Parse the table and return (value_2018, value_2017) as integers."""
    lines = [line.strip() for line in table_text.splitlines() if line.strip()]
    target_line = None
    for line in lines:
        if "net capitalized costs" in line.lower():
            target_line = line
            break
    if not target_line:
        raise ValueError("Unable to locate 'net capitalized costs' row in the provided text.")

    # Extract all groups of digits in the line (they will appear in order 2018, 2017)
    numbers = re.findall(r"[0-9]{3,}", target_line)  # pick sequences of at least 3 digits to avoid picking the years
    if len(numbers) < 2:
        raise ValueError("Could not find two numeric values for net capitalized costs.")

    value_2018 = int(numbers[0])
    value_2017 = int(numbers[1])
    return value_2018, value_2017


def compute_percentage_increase(new_val: int, old_val: int) -> str:
    # Using Decimal for accurate rounding to two decimals
    diff = Decimal(new_val - old_val)
    pct = (diff / Decimal(old_val)) * Decimal(100)
    pct = pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{pct}%"


def main(output_path: str):
    value_2018, value_2017 = extract_net_capitalized_costs(SCENARIO_TEXT)
    answer = compute_percentage_increase(value_2018, value_2017)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percentage increase in net capitalized costs between 2017 and 2018.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)