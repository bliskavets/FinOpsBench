import argparse
import re


def parse_table(table_str):
    """
    Parses the markdown‐style table and returns a mapping:
        {year:int -> {'ian':float, 'cmg':float, 'total':float}}
    """
    records = {}
    for line in table_str.strip().splitlines():
        line = line.strip()
        # Data rows start with a single pipe followed by content and end with a pipe
        if not (line.startswith('|') and len(line) > 1):
            continue
        # split while keeping empty between separators
        cells = [c.strip() for c in line.split('|')[1:-1]]  # drop first and last empty due to leading and trailing '|'
        if not cells:
            continue
        # We only care about rows that state balances (yearly)
        first_cell = cells[0].lower()
        m = re.match(r'balance as of december 31 (\d{4})', first_cell)
        if not m:
            continue
        year = int(m.group(1))
        try:
            ian_val = _to_float(cells[1])
            cmg_val = _to_float(cells[2])
            total_val = _to_float(cells[3]) if len(cells) > 3 else None
        except (IndexError, ValueError):
            continue
        records[year] = {'ian': ian_val, 'cmg': cmg_val, 'total': total_val}
    return records


def _to_float(value_str):
    """Removes $ , parentheses and converts to float."""
    value_str = value_str.replace('$', '').replace(',', '').strip()
    # handle parenthesis for negatives e.g., (128.1)
    if value_str.startswith('(') and value_str.endswith(')'):
        value_str = '-' + value_str[1:-1]
    return float(value_str)


def compute_percentage_decrease(val_2007: float, val_2009: float) -> float:
    if val_2007 == 0:
        raise ValueError("2007 value is zero, cannot compute percentage change.")
    return (val_2007 - val_2009) / val_2007 * 100


def format_percentage(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()

    # The table extracted from the scenario description.
    table = """
    ||ian|cmg|total 1|
    |-| -|-|-|
    |balance as of december 31 2007|$ 2789.7|$ 441.9|$ 3231.6|
    |current year acquisitions|99.5|1.8|101.3|
    |contingent and deferred payments for prior acquisitions|28.9|1.1|30.0|
    |other ( primarily foreign currency translation )|-128.1 ( 128.1 )|-13.9 ( 13.9 )|-142.0 ( 142.0 )|
    |balance as of december 31 2008|$ 2790.0|$ 430.9|$ 3220.9|
    |current year acquisitions2|5.2|2014|5.2|
    |contingent and deferred payments for prior acquisitions|14.2|2014|14.2|
    |other ( primarily foreign currency translation )|76.2|4.5|80.7|
    |balance as of december 31 2009|$ 2885.6|$ 435.4|$ 3321.0|
    """

    records = parse_table(table)

    if 2007 not in records or 2009 not in records:
        raise RuntimeError("Required years not found in the table.")

    val_2007 = records[2007]['cmg']
    val_2009 = records[2009]['cmg']

    pct_decrease = compute_percentage_decrease(val_2007, val_2009)
    answer = format_percentage(pct_decrease)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
