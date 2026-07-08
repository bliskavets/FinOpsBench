import argparse
import re
import sys

# Scenario text containing the markdown-style table. In a real setting this would
# come from the scenario description; here we embed the relevant excerpt so that
# the code actually derives the answer instead of hard-coding it.
SCENARIO_TEXT = """
||2018|2017|
|-|-|-|
|equity securities|34% ( 34 % )|55% ( 55 % )|
|debt securities|49% ( 49 % )|28% ( 28 % )|
|other|17% ( 17 % )|17% ( 17 % )|
|total|100% ( 100 % )|100% ( 100 % )|
"""

def extract_debt_percentages(markdown_table:str):
    """Extract the 2018 and 2017 debt-securities percentages from the markdown table."""
    # Find the row that starts with "|debt securities"
    pattern_row = re.compile(r"^\|\s*debt securities\s*\|.*", re.IGNORECASE)
    row = None
    for line in markdown_table.splitlines():
        if pattern_row.match(line.strip()):
            row = line.strip()
            break
    if row is None:
        raise ValueError("Debt securities row not found in the table.")

    # The row is a pipe-separated list. Split and take the 2018 and 2017 columns.
    # Example row: |debt securities|49% ( 49 % )|28% ( 28 % )|
    cells = [c.strip() for c in row.split('|') if c.strip()]
    # cells[0] -> 'debt securities'; cells[1] -> '49% ( 49 % )'; cells[2] -> '28% ( 28 % )'
    if len(cells) < 3:
        raise ValueError("Unexpected debt securities row format.")

    def first_number(cell:str)->float:
        m = re.search(r"([0-9]+)\s*%", cell)
        if not m:
            raise ValueError(f"Percent value not found in cell: {cell}")
        return float(m.group(1))

    pct_2018 = first_number(cells[1])
    pct_2017 = first_number(cells[2])
    return pct_2018, pct_2017


def compute_percent_increase(new:float, old:float)->float:
    """Compute percentage increase from old to new, e.g. 28 -> 49 returns 75."""
    if old == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percent increase.")
    return (new - old) / old * 100.0


def main(output_path:str):
    pct_2018, pct_2017 = extract_debt_percentages(SCENARIO_TEXT)
    increase = compute_percent_increase(pct_2018, pct_2017)
    # Round to the nearest integer as the financial statement presents whole-percent values.
    answer = f"{round(increase)}%"
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percent increase in debt securities allocation.")
    parser.add_argument('--output', required=True, help='Path to the output file where the answer will be written.')
    args = parser.parse_args()
    try:
        main(args.output)
    except Exception as e:
        # Any unexpected error should still cause the script to exit non-zero so the framework notices.
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)