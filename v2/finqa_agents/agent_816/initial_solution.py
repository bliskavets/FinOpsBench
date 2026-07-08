import argparse, re, json, sys

def extract_value(label, text):
    """Extract the numeric value that appears in the same line as the given label"""
    pattern = rf"{re.escape(label)}.*?([\d,]+)"
    m = re.search(pattern, text, flags=re.IGNORECASE)
    if not m:
        raise ValueError(f"Could not find value for label '{label}'")
    # remove commas and convert to int
    return int(m.group(1).replace(',', ''))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Scenario description & table as raw string
    scenario = """
    the following table summarizes the changes in the company 2019s valuation allowance: .

    ----
    Table:

    |balance at january 1 2011|$ 23788|
    |-|-|
    |increases in current period tax positions|1525|
    |decreases in current period tax positions|-3734 ( 3734 )|
    |balance at december 31 2011|$ 21579|
    |increases in current period tax positions|0|
    |decreases in current period tax positions|-2059 ( 2059 )|
    |balance at december 31 2012|$ 19520|
    |increases in current period tax positions|0|
    |decreases in current period tax positions|-5965 ( 5965 )|
    |balance at december 31 2013|$ 13555|
    ----
    """

    # Extract 2012 and 2013 year-end balances
    value_2012 = extract_value("balance at december 31 2012", scenario)
    value_2013 = extract_value("balance at december 31 2013", scenario)

    # Compute percentage change
    pct_change = (value_2013 - value_2012) / value_2012 * 100
    # Round to two decimal places, keep sign
    pct_change_rounded = round(pct_change, 2)
    # Format with sign if negative
    answer = f"{pct_change_rounded}%" if pct_change_rounded < 0 else f"+{pct_change_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()
