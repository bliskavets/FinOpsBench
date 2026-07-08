import argparse
import re

SCENARIO_TABLE = """
||12/31/2006|12/31/2007|12/31/2008|12/31/2009|12/31/2010|12/31/2011|
|-|-|-|-|-|-|-|
|ball corporation|$ 100.00|$ 104.05|$ 97.04|$ 121.73|$ 161.39|$ 170.70|
|dj us containers & packaging|$ 100.00|$ 106.73|$ 66.91|$ 93.98|$ 110.23|$ 110.39|
|s&p 500|$ 100.00|$ 105.49|$ 66.46|$ 84.05|$ 96.71|$ 98.75|
"""

def extract_ball_values(table_markdown: str):
    """Return list of float values for Ball Corporation from the markdown table"""
    # Find the line that starts with |ball corporation|
    pattern = re.compile(r"^\|\s*ball corporation\s*\|([^\n]+)", re.IGNORECASE | re.MULTILINE)
    m = pattern.search(table_markdown)
    if not m:
        raise ValueError("Ball Corporation row not found in the table")
    row_content = m.group(1)  # everything after the first pipe following the name
    # split by pipe and clean each cell
    cells = [c.strip() for c in row_content.strip().split('|') if c.strip()]
    values = []
    for cell in cells:
        # remove $ and commas
        number_str = re.sub(r"[^0-9.]+", "", cell)
        if number_str:
            values.append(float(number_str))
    return values

def compute_five_year_return(values):
    """Given list of yearly cumulative returns (starting with 2006 baseline=100),
       compute the 5-year percentage return rounded to nearest whole percent."""
    if len(values) < 6:
        raise ValueError("Need six annual values (start plus five years)")
    start_value = values[0]
    end_value = values[5]
    percentage_return = (end_value / start_value) * 100  # cumulative percentage of initial 100
    # Round to nearest whole number to match 171% format
    percentage_return_rounded = round(percentage_return)
    return f"{percentage_return_rounded}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    ball_values = extract_ball_values(SCENARIO_TABLE)
    answer = compute_five_year_return(ball_values)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()