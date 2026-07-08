import argparse
import re

def parse_table(table_str):
    """Parses the table string into a dict of {row_name: value}."""
    rows = {}
    for line in table_str.strip().split('\n'):
        if not line.strip():
            continue
        # split on first pipe or on comma
        parts = re.split(r'\|', line)
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) >= 2:
            name = parts[0].lower()
            # extract the first number (could include negative sign and parentheses)
            value_raw = parts[1]
            # remove commas and parentheses, handle negatives indicated by parentheses or minus sign
            value_raw_clean = value_raw.replace(',', '').strip()
            negative = False
            if value_raw_clean.startswith('-'):
                negative = True
                value_raw_clean = value_raw_clean[1:]
            elif value_raw_clean.startswith('(') and value_raw_clean.endswith(')'):
                negative = True
                value_raw_clean = value_raw_clean[1:-1]
            try:
                value = float(value_raw_clean)
            except ValueError:
                continue
            if negative:
                value = -value
            rows[name] = value
    return rows


def compute_percentage(rows):
    """Computes percentage of extensions discoveries and additions over end of year."""
    extensions_key = 'extensions discoveries and additions'
    end_key = 'end of year'
    if extensions_key not in rows or end_key not in rows:
        raise ValueError('Required rows not found in table.')
    extensions = rows[extensions_key]
    ending = rows[end_key]
    percentage = (extensions / ending) * 100 if ending != 0 else 0
    # round to one decimal like in the expected answer
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to output file')
    args = parser.parse_args()

    # The table extracted from the scenario description (manually copied here for reproducibility)
    table_str = """
    ( millions of barrels ) | 2008
    beginning of year |421
    revisions ( a ) |-30 ( 30 )
    extensions discoveries and additions|6
    production|-9 ( 9 )
    end of year|388
    """

    rows = parse_table(table_str)
    answer = compute_percentage(rows)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
