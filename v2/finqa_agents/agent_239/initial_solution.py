import argparse, re, sys, json, math

def parse_numeric(value_str: str) -> float:
    """Turn something like '$ 2,357' into 2357.0"""
    value_str = value_str.replace("$", "").replace(",", "").strip()
    try:
        return float(value_str)
    except ValueError:
        # if it is empty or invalid return NaN so we can catch later
        return float('nan')


def extract_2018_values(table_text: str):
    """Return a dict mapping row title -> 2018 numeric value"""
    values = {}
    # split into lines that look like table rows (contain '|')
    for line in table_text.strip().splitlines():
        # ignore header separator lines consisting of dashes
        if not line.strip().startswith('|'):
            continue
        # break line into cells
        cells = [cell.strip() for cell in line.split('|')[1:-1]]  # first and last are empty because line starts/ends with |
        if len(cells) < 4:
            continue  # malformed
        row_name, y2018, y2017, y2016 = cells[:4]
        if row_name.lower() in ["cash from operations", "non-cash items ( 1 )", "non-cash items (1)"]:
            values[row_name.lower()] = parse_numeric(y2018)
    return values


def compute_percentage(numerator: float, denominator: float) -> str:
    if denominator == 0 or math.isnan(denominator) or math.isnan(numerator):
        raise ValueError("Invalid values for percentage calculation")
    pct = round((numerator / denominator) * 100)
    return f"{pct}%"


def main(output_path: str):
    # The table copied exactly from the scenario description
    table_text = """
    |( $ in millions )|2018|2017|2016|
    |-|-|-|-|
    |cash from operations|$ 2357|$ 2227|$ 1619|
    |non-cash items ( 1 )|287|1397|514|
    """

    values_2018 = extract_2018_values(table_text)

    # Normalize keys we care about
    cash_ops = values_2018.get("cash from operations")
    non_cash = None
    for k in values_2018:
        if k.startswith("non-cash items"):
            non_cash = values_2018[k]
            break

    if cash_ops is None or non_cash is None:
        raise RuntimeError("Failed to extract necessary values from the table")

    answer = compute_percentage(non_cash, cash_ops)

    with open(output_path, 'w') as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the final answer')
    args = parser.parse_args()
    main(args.output)
