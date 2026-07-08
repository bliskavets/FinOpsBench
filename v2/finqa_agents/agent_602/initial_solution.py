import argparse, re, textwrap

document = textwrap.dedent("""
jpmorgan chase & co./2010 annual report 197 the following table shows the current credit risk of derivative receivables after netting adjustments , and the current liquidity risk of derivative payables after netting adjustments , as of december 31 , 2010 and 2009. .

----
Table:

|december 31 ( in millions )|derivative receivables 2010|derivative receivables 2009|derivative receivables 2010|2009|
|-|-|-|-|-|
|gross derivative fair value|$ 1529412|$ 1565518|$ 1485109|$ 1519183|
|netting adjustment 2013offsettingreceivables/payables|-1376969 ( 1376969 )|-1419840 ( 1419840 )|-1376969 ( 1376969 )|-1419840 ( 1419840 )|
|netting adjustment 2013 cashcollateral received/paid|-71962 ( 71962 )|-65468 ( 65468 )|-38921 ( 38921 )|-39218 ( 39218 )|
|carrying value onconsolidated balancesheets|$ 80481|$ 80210|$ 69219|$ 60125|
----
""")

def extract_max_credit_risk(text: str) -> int:
    """Extract the maximum carrying value from the table (in millions)."""
    # Find the table lines only
    table_started = False
    lines = []
    for line in text.splitlines():
        if line.strip().startswith('|'):
            table_started = True
            lines.append(line)
        else:
            if table_started:
                # we reached the end of the table
                break
    # Parse rows
    max_value = None
    for row in lines:
        # ignore markdown separators like |-| etc.
        if set(row.strip()) <= {'|', '-', ' '}:
            continue
        cells = [cell.strip() for cell in row.strip().split('|')[1:-1]]  # remove first and last empty due to leading/ending |
        if not cells:
            continue
        row_header = cells[0].lower()
        if 'carrying value' in row_header:
            # extract numbers from remaining cells
            for cell in cells[1:]:
                # remove $, commas, spaces, parentheses content
                # keep negative sign if exists
                # only take the first continuous number (with possible sign)
                m = re.search(r'-?\d+', cell.replace(',', ''))
                if m:
                    value = int(m.group())
                    if (max_value is None) or (value > max_value):
                        max_value = value
            break  # we don't need other rows
    if max_value is None:
        raise ValueError("Could not find carrying value row in the table.")
    return max_value

def main():
    parser = argparse.ArgumentParser(description="Compute the maximum credit risk booked in the last four years (in millions).")
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    result = extract_max_credit_risk(document)
    # Write the answer as a string
    with open(args.output, 'w') as f_out:
        f_out.write(str(result))

if __name__ == '__main__':
    main()
