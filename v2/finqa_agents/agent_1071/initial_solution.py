import argparse
import re

SCENARIO_TABLE = """
|kinder morgan liquids terminals llc-n.j . development revenue bonds due january 15 2018 kinder morgan columbus llc-5.50% ( llc-5.50 % ) ms development revenue note due september 1 2022|25.0 8.2|25.0 8.2|
|-|-|-|
|kinder morgan operating l.p . 201cb 201d-jackson-union cos . il revenue bonds due april 1 2024|23.7|23.7|
|international marine terminals-plaquemines la revenue bonds due march 15 2025|40.0|40.0|
|other miscellaneous subsidiary debt|1.3|1.3|
|unamortized debt discount on long-term debt|-20.3 ( 20.3 )|-21.2 ( 21.2 )|
|current maturities of long-term debt|-1263.3 ( 1263.3 )|-596.6 ( 596.6 )|
|total long-term debt 2013 kmp|$ 10282.8|$ 10007.5|
"""

def extract_number(cell: str) -> float:
    """Extract the *absolute* numeric value contained in a table cell.

    The cell may include a leading "$", commas, a leading minus sign that
    denotes re-classification (and therefore should be ignored), or a pair of
    parentheses that shows the positive value of a number shown as negative in
    the financial statement.  We always return the *positive* amount we find.
    """
    # Remove commas and dollar signs for easier parsing
    cleaned = cell.replace(',', '').replace('$', '')

    # First, look for a number inside parentheses – e.g. "-1263.3 ( 1263.3 )"
    paren_match = re.search(r'\(\s*([-+]?[0-9]*\.?[0-9]+)\s*\)', cleaned)
    if paren_match:
        return float(paren_match.group(1))

    # Otherwise just look for the first number in the text
    num_match = re.search(r'[-+]?[0-9]*\.?[0-9]+', cleaned)
    if not num_match:
        raise ValueError(f"No numeric value found in cell: {cell}")

    # We return the absolute value so that a leading minus sign is ignored
    return abs(float(num_match.group(0)))


def get_value_for_row(keyword: str) -> float:
    """Return the amount (float) from the **first numeric column** of the row
    whose label contains `keyword` (case-insensitive).
    """
    for raw_line in SCENARIO_TABLE.strip().split('\n'):
        if not raw_line.startswith('|'):
            continue  # skip any non-table lines (defensive)

        # Skip the markdown header separator row "|-|-|-|"
        if raw_line.strip() == '|-|-|-|':
            continue

        parts = raw_line.split('|')
        # After splitting: parts[0] is empty (because line starts with "|")
        # parts[1] is the row label; parts[2] is the first numeric column.
        if len(parts) < 3:
            continue  # malformed row – ignore

        label = parts[1].strip().lower()
        if keyword.lower() in label:
            cell_value = parts[2]  # first numeric column
            return extract_number(cell_value)

    raise ValueError(f"Keyword '{keyword}' not found in table")


def compute_aggregate_long_term_debt_2013_kmp() -> float:
    """Compute the aggregate long-term debt (inclusive of current maturities)."""
    total_long_term = get_value_for_row("total long-term debt 2013 kmp")
    current_maturities = get_value_for_row("current maturities of long-term debt")
    aggregate = total_long_term + current_maturities
    # Round to one decimal place as in the expected answer
    return round(aggregate, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    answer = compute_aggregate_long_term_debt_2013_kmp()

    with open(args.output, 'w') as fp:
        fp.write(str(answer))


if __name__ == '__main__':
    main()