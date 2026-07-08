import argparse, re, json, sys, textwrap, math

def parse_table(table_text):
    """Very tiny ad-hoc parser for the specific pipe-separated table that appears in the scenario
    It returns a dict mapping the row header to the numeric value found (as float).
    """
    rows = []
    for line in table_text.strip().splitlines():
        # ignore separator rows that only contain dashes or are empty
        if not line.strip():
            continue
        # Split on the first pipe character (the table is of the form |key|value|)
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 2:
            continue
        key, value = parts[0], parts[1]
        # extract the first numeric substring from the value
        num_match = re.search(r"-?\d+[\d,]*\.?\d*", value.replace(',', ''))
        if not num_match:
            continue
        num = float(num_match.group().replace(',',''))
        rows.append((key.lower(), num))
    return dict(rows)

def compute_percentage_change(begin_val, end_val, precision=1):
    change = (end_val - begin_val) / begin_val * 100
    # Round to the desired precision following conventional financial presentation (1 decimal)
    return round(change, precision)

def main():
    scenario_table = textwrap.dedent(
        """
        |december 31 2009|$ 51|
        |-|-|
        |purchases|3|
        |investment returns|4|
        |december 31 2010|58|
        |purchases|33|
        |investment returns|-1 ( 1 )|
        |december 31 2011|$ 90|
        """
    )

    data = parse_table(scenario_table)

    # Extract year-end balances for 2009 and 2010. Keys have been lowered in parser
    bal_2009 = data.get('december 31 2009')
    bal_2010 = data.get('december 31 2010')

    if bal_2009 is None or bal_2010 is None:
        raise ValueError("Could not locate required year-end balances in table")

    pct_change = compute_percentage_change(bal_2009, bal_2010)
    answer = f"{pct_change}%"

    return answer

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the percentage change in Devon's level 3 plan assets from 2009 to 2010")
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    result = main()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
