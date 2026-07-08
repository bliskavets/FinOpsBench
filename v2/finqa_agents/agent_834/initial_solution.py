import argparse
import re

def extract_table_data(table_str):
    """Parse the markdown-style table and return a dict of {row_name: {year: value}}"""
    lines = [ln.strip() for ln in table_str.strip().split('\n') if ln.strip()]
    # First two lines are header separator (||2007|2006|2005|) and delimiter (|-|-|-|-|)
    header = lines[0].strip('|').split('|')  # ['', '2007', '2006', '2005', ''] → after strip
    years = [y.strip() for y in header if y.strip().isdigit()]
    data = {}
    for ln in lines[2:]:  # skip header + delimiter
        parts = ln.strip('|').split('|')
        # parts[0] row name, then each value, last may be '' due to ending |
        row_name = parts[0].strip().lower()
        row_values = {}
        for idx, yr in enumerate(years, start=1):
            if idx >= len(parts):
                continue
            val_str = parts[idx]
            # remove $ , commas, spaces
            num_str = re.sub(r'[^0-9.-]', '', val_str)
            if not num_str:
                continue
            row_values[int(yr)] = float(num_str)
        data[row_name] = row_values
    return data

def compute_percentage(recurring_leasing_costs, total):
    if total == 0:
        return 0
    return round(recurring_leasing_costs / total * 100, 1)


def main():
    table_markdown = """
    ||2007|2006|2005|
    |-|-|-|-|
    |recurring tenant improvements|$ 45296|$ 41895|$ 60633|
    |recurring leasing costs|32238|32983|33175|
    |building improvements|8402|8122|15232|
    |totals|$ 85936|$ 83000|$ 109040|
    """

    data = extract_table_data(table_markdown)

    year = 2007
    leasing_costs = data['recurring leasing costs'][year]
    total_recurring = data['totals'][year]

    percent = compute_percentage(leasing_costs, total_recurring)
    answer = f"{percent}%"
    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()
    ans = main()
    with open(args.output, 'w') as f:
        f.write(ans)
