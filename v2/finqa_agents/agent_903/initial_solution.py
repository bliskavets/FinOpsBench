import argparse, re, sys, textwrap

def parse_table(text):
    """Very small and robust parser that collects the numeric value that appears
    right after a $ sign (or at the beginning of the cell) in the
    `operatingleases` column for every row as well as the `total minimum
    lease payments` row. It returns a mapping from row-label (lower-cased) to
    numeric amount.
    """
    amounts = {}
    # split the table away from the narrative (between the dashed lines)
    inside_table = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("----"):
            inside_table = not inside_table  # toggle at each dashed separator
            continue
        if not inside_table or not line:
            continue
        # the markdown table header/sep lines begin with '|', skip header lines
        if line.startswith('|millions') or line.startswith('|-'):
            continue
        if not line.startswith('|'):
            continue
        # remove leading and trailing '|' then split on '|' – there should be 3
        parts = [p.strip() for p in line.strip('|').split('|')]
        if len(parts) < 3:
            continue  # malformed line (should not happen)
        label, op_leases_cell, _ = parts  # capital leases column unused
        label_key = label.lower()
        # we only care about numeric rows that contain a dollar sign or digits
        # extract first number that looks like "1234" possibly with commas
        m = re.search(r'[\$]?\s*([0-9,]+)', op_leases_cell.replace("$", ""))
        if m:
            num = int(m.group(1).replace(',', ''))
            amounts[label_key] = num
    return amounts

SCENARIO_WITH_TABLE = textwrap.dedent("""
14 .
leases we lease certain locomotives , freight cars , and other property .
... (scenario text omitted for brevity in code excerpt) ...
future minimum lease payments for operating and capital leases with initial or remaining non-cancelable lease terms in excess of one year as of december 31 , 2009 were as follows : millions of dollars operating leases capital leases .

----
Table:

|millions of dollars|operatingleases|capital leases|
|-|-|-|
|2010|$ 576|$ 290|
|2011|570|292|
|2012|488|247|
|2013|425|256|
|2014|352|267|
|later years|2901|1623|
|total minimum lease payments|$ 5312|$ 2975|
|amount representing interest|n/a|-914 ( 914 )|
|present value of minimum lease payments|n/a|$ 2061|
----

... remaining scenario text ...
""")

def compute_current_liability_portion(table_text):
    amounts = parse_table(table_text)
    # The portion of operating leases that are current liabilities is defined
    # as the amount due within the next fiscal year (label "2010") divided by
    # the total minimum lease payments.
    current_due = amounts.get('2010')
    total_min = amounts.get('total minimum lease payments')
    if current_due is None or total_min is None or total_min == 0:
        raise ValueError("Could not extract required values from the table")
    portion = current_due / total_min * 100  # get percentage
    # round to one decimal place as in the expected answer
    return f"{portion:.1f}%"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Where to write the answer')
    args = parser.parse_args()

    answer = compute_current_liability_portion(SCENARIO_WITH_TABLE)
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()
