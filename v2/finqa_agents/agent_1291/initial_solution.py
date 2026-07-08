import argparse
import re

SCENARIO_TABLE = """
|december 31 ( in dollars )|2013|2014|2015|2016|2017|2018|
|-|-|-|-|-|-|-|
|jpmorgan chase|$ 100.00|$ 109.88|$ 119.07|$ 160.23|$ 203.07|$ 189.57|
|kbw bank index|100.00|109.36|109.90|141.23|167.49|137.82|
|s&p financial index|100.00|115.18|113.38|139.17|169.98|147.82|
|s&p 500 index|100.00|113.68|115.24|129.02|157.17|150.27|
"""

def extract_final_value(table_str: str) -> float:
    """Extract the 2018 value for JPMorgan Chase from the markdown table."""
    # find the line that starts with the company name (case-insensitive)
    pattern_line = re.compile(r"^\|\s*jpmorgan chase\s*\|(.+)$", re.IGNORECASE | re.MULTILINE)
    match = pattern_line.search(table_str)
    if not match:
        raise ValueError("JPMorgan Chase row not found in the table.")

    row_rest = match.group(1)  # the part after the first pipe
    # split by pipe and strip spaces
    cells = [cell.strip() for cell in row_rest.split('|') if cell.strip()]
    # we expect six cells corresponding to 2013-2018 values
    if len(cells) < 6:
        raise ValueError("Unexpected number of columns in the JPMorgan Chase row.")

    final_cell = cells[-1]
    # remove dollar signs, commas and spaces
    final_value_str = re.sub(r"[^0-9.]+", "", final_cell)
    return float(final_value_str)


def compute_average_uncompounded(final_value: float, years: int = 5) -> float:
    """Given the cumulative ending value (starting from 100), compute the average
    uncompounded annual return, defined here as (ending_value / years)."""
    return final_value / years


def format_percentage(value: float, precision: int = 1) -> str:
    """Format a float as a percentage string with the desired precision."""
    return f"{round(value, precision):.{precision}f}%" if precision else f"{value}%"


def main():
    parser = argparse.ArgumentParser(description="Compute JPMorgan Chase average uncompounded annual return.")
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    final_val = extract_final_value(SCENARIO_TABLE)
    avg_return = compute_average_uncompounded(final_val, 5)
    answer_str = format_percentage(avg_return, 1)

    with open(args.output, 'w') as f_out:
        f_out.write(answer_str)

if __name__ == "__main__":
    main()