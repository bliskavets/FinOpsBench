import argparse
import re

# Embedding the scenario description (excerpt needed for the computation)
SCENARIO_TEXT = """
working capital increased by $ 77 million from $ 809 million at december 31 , 2014 to $ 886 million at december 31 , 2015 .
"""

# Embedding the table as presented in the prompt
TABLE_TEXT = """
|years ended december 31 ( millions except percentage data )|2015|2014|2013|
|-|-|-|-|
|revenue|$ 7426|$ 7834|$ 7789|
|operating income|1506|1648|1540|
|operating margin|20.3% ( 20.3 % )|21.0% ( 21.0 % )|19.8% ( 19.8 % )|
"""


def extract_working_capitals(text: str):
    """Return working capital for 2014 and 2015 as (wc_2014, wc_2015)."""
    # Regex searches for the pattern "from $ <num> million ... to $ <num> million"
    pattern = re.compile(r"working capital[^$]*\$\s*(\d+)\s*million[^$]*\$\s*(\d+)\s*million", re.IGNORECASE)
    match = pattern.search(text)
    if not match:
        raise ValueError("Working capital figures not found in scenario text.")
    wc_2014 = int(match.group(1))
    wc_2015 = int(match.group(2))
    return wc_2014, wc_2015


def extract_revenue_2015(table_text: str):
    """Parse the markdown-like table to get 2015 revenue as integer."""
    for line in table_text.splitlines():
        if line.lower().startswith('|revenue'):
            # split by '|', strip spaces
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            # cells[1] corresponds to 2015 column
            revenue_cell = cells[1]
            # remove dollar sign and commas/spaces
            revenue_num = int(re.sub(r'[^0-9]', '', revenue_cell))
            return revenue_num
    raise ValueError("Revenue row not found in table text.")


def compute_working_capital_turnover(wc_2014: int, wc_2015: int, revenue_2015: int) -> float:
    """Compute working capital turnover for 2015 rounded to one decimal place."""
    average_wc = (wc_2014 + wc_2015) / 2
    turnover = revenue_2015 / average_wc
    return round(turnover, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    wc_2014, wc_2015 = extract_working_capitals(SCENARIO_TEXT)
    revenue_2015 = extract_revenue_2015(TABLE_TEXT)

    turnover_2015 = compute_working_capital_turnover(wc_2014, wc_2015, revenue_2015)

    # Write the answer as a string
    with open(args.output, 'w') as f:
        f.write(str(turnover_2015))


if __name__ == '__main__':
    main()
