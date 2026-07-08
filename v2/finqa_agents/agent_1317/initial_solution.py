import argparse, re, sys

SCENARIO_WITH_TABLE = """
the containerboard group ( a division of tenneco packaging inc. ) notes to combined financial statements ( continued ) april 11 , 1999 5 .
pension and other benefit plans ( continued ) the funded status of the group 2019s allocation of defined benefit plans , excluding the retirement plan , reconciles with amounts recognized in the 1998 statements of assets and liabilities and interdivision account as follows ( in thousands ) : actuarial present value at september 30 , 1998 2014 .

----
Table:

|vested benefit obligation|$ -98512 ( 98512 )|
|-|-|
|accumulated benefit obligation|-108716 ( 108716 )|
|projected benefit obligation|$ -108716 ( 108716 )|
|plan assets at fair value at september 30 1998|146579|
|unrecognized transition liability|-1092 ( 1092 )|
|unrecognized net gain|-14623 ( 14623 )|
|unrecognized prior service cost|13455|
|prepaid pension cost at december 31 1998|$ 35603|
----
"""

def extract_numeric(value_str: str) -> float:
    """Given a cell content like '$ 35603' or '-108716 ( 108716 )', return the absolute numeric value."""
    # Remove $ , commas and parentheses content, keep leading sign if any
    # First, if there is a parenthetical ( e.g., "-98512 ( 98512 )" ), take the first number before space
    first_token = value_str.strip().split()[0]
    # Remove $ sign
    first_token = first_token.replace('$', '')
    # Remove commas
    first_token = first_token.replace(',', '')
    try:
        return float(first_token)
    except ValueError:
        # In case something unexpected, attempt to extract digits with regex
        nums = re.findall(r"-?\d+\.?\d*", value_str)
        return float(nums[0]) if nums else 0.0

def get_value_for_row(row_title: str) -> float:
    """Parse SCENARIO_WITH_TABLE to extract numeric value for a given row title."""
    pattern = re.compile(rf"\|\s*{re.escape(row_title)}\s*\|([^|]+)\|", re.IGNORECASE)
    match = pattern.search(SCENARIO_WITH_TABLE)
    if not match:
        raise ValueError(f"Row with title '{row_title}' not found in table.")
    cell_content = match.group(1)
    return extract_numeric(cell_content)

def compute_percentage(numerator: float, denominator: float) -> str:
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero, cannot compute percentage.")
    pct = round((numerator / denominator) * 100, 1)
    # Ensure trailing .0 is kept because we need one decimal place
    return f"{pct:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    prior_service_cost = get_value_for_row('unrecognized prior service cost')
    prepaid_pension_cost = get_value_for_row('prepaid pension cost at december 31 1998')

    answer = compute_percentage(prior_service_cost, prepaid_pension_cost)

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
