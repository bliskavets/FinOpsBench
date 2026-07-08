import argparse, re, json, math, sys, os

def extract_operating_profits(scenario: str):
    """Parse the scenario text and return list of operating profit numbers for 2010, 2009, 2008 in millions."""
    # We look for the markdown table row that starts with a vertical bar and the text "operating profit"
    pattern = re.compile(r"\|\s*operating profit\s*\|([^\n]+)")
    match = pattern.search(scenario.lower())
    if not match:
        raise ValueError("Could not find operating profit row in scenario text")

    # The captured group contains something like: "1712|1660|1583|"
    tail = match.group(1)
    # Split by '|' and clean each number
    raw_numbers = [t.strip() for t in tail.split('|') if t.strip()]
    numbers = []
    for token in raw_numbers:
        # remove any non-digit char (such as $ , % etc.)
        cleaned = re.sub(r"[^0-9\.\-]", "", token)
        if cleaned:
            try:
                numbers.append(float(cleaned))
            except ValueError:
                pass
    if len(numbers) < 3:
        raise ValueError(f"Expected at least three numbers for operating profit, got {numbers}")
    return numbers[:3]  # 2010, 2009, 2008 order as they appear


def compute_average(nums):
    return sum(nums) / len(nums)


def round_to_int(value):
    # Round half up to nearest integer like spreadsheet default
    return int(round(value))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # -------- Scenario text (including table) --------
    scenario_text = """
operating profit for the segment increased 10% ( 10 % ) in 2009 compared to 2008 .
... (full scenario omitted for brevity in this script comment) ...
----
Table:

|( in millions )|2010|2009|2008|
|-|-|-|-|
|net sales|$ 14363|$ 13532|$ 12803|
|operating profit|1712|1660|1583|
|operating margin|11.9% ( 11.9 % )|12.3% ( 12.3 % )|12.4% ( 12.4 % )|
|backlog at year-end|23200|23100|23500|
----
net sales for electronic systems increased by 6% ( 6 % ) in 2010 compared to 2009 .
"""

    profits = extract_operating_profits(scenario_text)
    # profits correspond to [2010, 2009, 2008]
    avg_profit = compute_average(profits)
    answer_int = round_to_int(avg_profit)
    answer_str = str(answer_int)

    with open(args.output, 'w') as f:
        f.write(answer_str)


if __name__ == '__main__':
    main()