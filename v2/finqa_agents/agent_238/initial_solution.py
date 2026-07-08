import argparse
import re

# The scenario description including the table that we will parse.
SCENARIO = """
celanese corporation and subsidiaries notes to consolidated financial statements ( continued ) 2022 amend certain material agreements governing bcp crystal 2019s indebtedness ; 2022 change the business conducted by celanese holdings and its subsidiaries ; and 2022 enter into hedging agreements that restrict dividends from subsidiaries .
...
----
Table:

||total ( in$ millions )|
|-|-|
|2006|155|
|2007|29|
|2008|22|
|2009|40|
|2010|28|
|thereafter ( 1 )|3163|
|total|3437|
----
"""

def parse_debt_table(text: str):
    """Parse the markdown-like debt table and return a dict of {year(str): value(int)}"""
    # The table is between two lines made solely of dashes (----)
    tables = re.split(r"^-{4,}$", text, flags=re.MULTILINE)
    if len(tables) < 3:
        return {}
    table_text = tables[1]  # content between the two ---- delimiters

    debt = {}
    # Each meaningful row starts with a single pipe followed by the year/label
    for line in table_text.splitlines():
        line = line.strip()
        # interested only in lines of the form |<something>|<number>| (two pipes)
        m = re.match(r"\|([^|]+)\|(\d+)\|", line)
        if m:
            year_label = m.group(1).strip()
            value = int(m.group(2))
            debt[year_label] = value
    return debt

def compute_average_for_years(debt_dict, start_year=2006, end_year=2010):
    """Compute the arithmetic average of debt maturities for the inclusive range of years."""
    years = list(range(start_year, end_year + 1))
    values = []
    for y in years:
        y_str = str(y)
        if y_str not in debt_dict:
            raise ValueError(f"Year {y} not found in debt table.")
        values.append(debt_dict[y_str])
    return sum(values) / len(values)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer into")
    args = parser.parse_args()

    debt_dict = parse_debt_table(SCENARIO)
    avg = compute_average_for_years(debt_dict, 2006, 2010)

    # Ensure we represent it exactly as in the correct answer: one decimal place
    answer_str = f"{avg:.1f}" if avg % 1 else str(int(avg))

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)

if __name__ == "__main__":
    main()
