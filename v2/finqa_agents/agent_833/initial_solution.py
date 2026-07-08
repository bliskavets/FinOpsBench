import argparse
import re

def extract_year_dividends(table_markdown: str):
    """Parse the markdown table and return the numeric dividends for 2018 and 2017 (year row)."""
    lines = [ln.strip() for ln in table_markdown.split('\n') if ln.strip()]
    # Skip header and separator lines, look for the row that starts with "year"
    year_line = None
    for ln in lines:
        if ln.lower().startswith('|year|'):
            year_line = ln
            break
    if year_line is None:
        raise ValueError("Could not find year row in table")

    # Remove leading and trailing pipe then split by '|'
    cols = [c.strip() for c in year_line.strip('|').split('|')]
    # Expected: [year, 2018 dividend, 2017 dividend]
    if len(cols) < 3:
        raise ValueError("Unexpected table structure for year row")

    def to_float(value: str):
        # remove $ and commas and whitespace
        cleaned = re.sub(r'[^0-9.]+', '', value)
        return float(cleaned)

    div_2018 = to_float(cols[1])
    div_2017 = to_float(cols[2])
    return div_2018, div_2017


def compute_percentage_change(new: float, old: float, decimals: int = 1):
    change = (new - old) / old * 100
    # round according to typical financial reporting (one decimal place)
    return round(change, decimals)


def main(output_path: str):
    # Scenario description and table (only the table is strictly required for the calculation, but we include both
    # to demonstrate working with the provided scenario data).
    scenario_text = (
        "part ii item 5 . market for registrant 2019s common equity , related stockholder matters ..."
    )

    table_markdown = """
|quarter|dividends paid per share 2018|dividends paid per share 2017|
|-|-|-|
|first|$ 2.00|$ 1.82|
|second|2.00|1.82|
|third|2.00|1.82|
|fourth|2.20|2.00|
|year|$ 8.20|$ 7.46|
"""

    div_2018, div_2017 = extract_year_dividends(table_markdown)
    pct_change = compute_percentage_change(div_2018, div_2017)

    answer = f"{pct_change}%"

    # write answer
    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change in dividends per share from 2017 to 2018.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)