import argparse
import re
import sys
from typing import List

def extract_joint_venture_debt_numbers(scenario: str) -> List[int]:
    """Parse the scenario text, locate the joint venture debt row in the markdown
    table and return the list of numeric values as integers (in order:
    2012,2013,2014,2015,2016,thereafter,total)"""

    # Regular expression to find the table row that starts with "|joint venture debt|"
    pattern = re.compile(r"\|\s*joint venture debt\s*\|([^\n]+)")
    match = pattern.search(scenario.lower())
    if not match:
        raise ValueError("Could not locate the 'joint venture debt' row in the scenario text.")

    # Extract the part after the first pipe (the captured group)
    row_body = match.group(1)  # e.g. "176457|93683|123983|102476|527814|800102|1824515|"

    # Split by pipe and clean each cell
    raw_cells = row_body.split('|')
    numbers: List[int] = []
    for cell in raw_cells:
        cell_clean = cell.strip()
        if not cell_clean:
            continue  # Skip empty cells (can appear due to trailing pipe)
        # Remove $ signs, commas, and any spaces
        cell_clean = cell_clean.replace('$', '').replace(',', '').replace(' ', '')
        if cell_clean == '':
            continue
        try:
            numbers.append(int(cell_clean))
        except ValueError:
            raise ValueError(f"Non-numeric value encountered in joint venture debt row: '{cell_clean}'")

    if len(numbers) < 7:
        raise ValueError("Expected at least 7 numeric columns for joint venture debt (2012-2016, thereafter, total).")

    return numbers[:7]  # We only need the first 7 (ignore any extras just in case)


def compute_difference(numbers: List[int]) -> int:
    """Given the numeric columns for joint venture debt, compute the required difference.
    numbers index mapping:
    0: 2012
    1: 2013
    2: 2014
    3: 2015
    4: 2016
    5: thereafter
    6: total (unused here)
    """
    first_five_sum = sum(numbers[0:5])  # 2012-2016 inclusive (indices 0-4)
    thereafter = numbers[5]
    return first_five_sum - thereafter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    # Scenario text (excerpt containing the table). In a real setting this would be provided externally.
    scenario_text = r"""
    ||2012|2013|2014|2015|2016|thereafter|total|
    |-| -|-|-|-|-|-|-|
    |property mortgages|$ 52443|$ 568649|$ 647776|$ 270382|$ 556400|$ 2278190|$ 4373840|
    |revolving credit facility|2014|2014|2014|2014|350000|2014|350000|
    |trust preferred securities|2014|2014|2014|2014|2014|100000|100000|
    |senior unsecured notes|119423|2014|98578|657|274804|777194|1270656|
    |capital lease|1555|1555|1555|1592|1707|42351|50315|
    |ground leases|33429|33429|33429|33429|33533|615450|782699|
    |estimated interest expense|312672|309280|269286|244709|212328|470359|1818634|
    |joint venture debt|176457|93683|123983|102476|527814|800102|1824515|
    |total|$ 695979|$ 1006596|$ 1174607|$ 653245|$ 1956586|$ 5083646|$ 10570659|
    """

    numbers = extract_joint_venture_debt_numbers(scenario_text)
    difference = compute_difference(numbers)

    # Write the answer as a string
    with open(args.output, 'w') as f_out:
        f_out.write(str(difference))

if __name__ == '__main__':
    main()
