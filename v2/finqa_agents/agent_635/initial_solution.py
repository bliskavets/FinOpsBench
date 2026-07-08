import argparse

def parse_table(table_str):
    """Parses the markdown-like table and returns list of (year, amount_int)."""
    lines = [ln.strip() for ln in table_str.strip().splitlines() if ln.strip()]
    # skip header lines starting with || or |-| etc.
    data_rows = []
    for ln in lines:
        if ln.startswith('|') and ln.count('|') >= 3:
            # split keeping only inner fields
            parts = [p.strip() for p in ln.split('|')[1:-1]]  # drop first and last empty due to leading/trailing pipe
            if len(parts) != 2:
                continue  # header or malformed
            year_str, amount_str = parts
            # Remove characters $, commas, spaces
            amount_clean = amount_str.replace('$', '').replace(',', '').replace(' ', '')
            try:
                amount_int = int(amount_clean)
            except ValueError:
                continue  # skip header lines with text
            data_rows.append((int(year_str), amount_int))
    return data_rows

def compute_sum_for_first_five_years(data_rows):
    """Assumes data_rows are for consecutive years starting 2009. Computes sum of five rows."""
    # Sort by year just in case
    data_rows_sorted = sorted(data_rows, key=lambda x: x[0])
    first_five = data_rows_sorted[:5]
    total = sum(amount for _, amount in first_five)
    return total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    # Hard-coded table string extracted from scenario (the agent will not see this in later stages).
    table_str = """
    ||amount ( in thousands )|
    |-| -|
    |2009|$ 516019|
    |2010|$ 763036|
    |2011|$ 897367|
    |2012|$ 3625459|
    |2013|$ 579461|
    """

    data_rows = parse_table(table_str)
    total = compute_sum_for_first_five_years(data_rows)

    # Write total as integer (not in thousands, since table already thousands)
    with open(args.output, 'w') as f:
        f.write(str(total))

if __name__ == '__main__':
    main()