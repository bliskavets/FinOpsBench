import argparse
import re

SCENARIO_TABLE = """
|calendar year:|pre-tax catastrophe losses|
|-|-|
|( dollars in millions )||
|2017|$ 1472.6|
|2016|301.2|
|2015|53.8|
|2014|56.3|
|2013|194.0|
"""


def parse_table(table_markdown: str):
    """Parse the markdown table and return a list of tuples (year:int, loss:float)."""
    rows = []
    # split by newline, ignore header and separator rows
    for line in table_markdown.strip().splitlines():
        line = line.strip()
        if not line.startswith('|') or line.startswith('|calendar') or line.startswith('|-|') or 'dollars in millions' in line:
            continue
        parts = [cell.strip() for cell in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        year_str, loss_str = parts[0], parts[1]
        # clean year
        try:
            year = int(re.sub(r'[^0-9]', '', year_str))
        except ValueError:
            continue
        # clean loss to float
        loss_clean = re.sub(r'[\$,]', '', loss_str)
        try:
            loss = float(loss_clean)
        except ValueError:
            continue
        rows.append((year, loss))
    return rows


def compute_total_last_three_years(rows):
    # sort by year descending and take 3
    rows_sorted = sorted(rows, key=lambda x: x[0], reverse=True)
    last_three = rows_sorted[:3]
    total = sum(loss for _, loss in last_three)
    return total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)
    total = compute_total_last_three_years(rows)
    answer = f"{total}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()
