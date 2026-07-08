import argparse
import re


def parse_table(table_text):
    """Parse the markdown style table and return a dict {year: value(float)}"""
    rows = [row.strip() for row in table_text.strip().splitlines() if row.strip()]
    data = {}
    # skip header (first two rows)
    for row in rows[2:]:
        # each row like |2014|$ 672|
        parts = [p.strip() for p in row.split('|') if p.strip()]
        if len(parts) != 2:
            continue
        year, amount_str = parts
        # remove $ and commas and spaces
        amount_clean = re.sub(r'[^0-9.]+', '', amount_str)
        if not amount_clean:
            continue
        data[year] = float(amount_clean)
    return data


def compute_average(table_text, years):
    data = parse_table(table_text)
    selected_vals = [data[y] for y in years if y in data]
    if not selected_vals:
        raise ValueError("No matching years found in table.")
    return sum(selected_vals) / len(selected_vals)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # The markdown table extracted from the scenario description
    table_text = """
    |year ended|operating premises leases|
    |-|-|
    |2014|$ 672|
    |2015|656|
    |2016|621|
    |2017|554|
    |2018|481|
    |thereafter|2712|
    """

    avg_val = compute_average(table_text, ['2014', '2015', '2016'])
    # round to 2 decimal places as in the expected answer formatting
    answer = f"{avg_val:.2f}"

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    main()