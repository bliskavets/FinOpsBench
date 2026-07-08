import argparse
import re


def extract_goodwill_balances(text: str):
    """Extracts the goodwill balances for 2016 and 2015 from the table in the text.
    Returns tuple (balance_2016, balance_2015) as integers.
    """
    # We will locate the specific row that contains "balance at end of year"
    # The row format looks like: |balance at end of year|$ 1679116|$ 1636526|
    pattern = re.compile(r"\|\s*balance at end of year\s*\|\s*\$?\s*([\d,]+)\s*\|\s*\$?\s*([\d,]+)")
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find goodwill balances in the provided text.")

    bal_2016_str, bal_2015_str = match.groups()
    # Remove commas (if any) and convert to int
    bal_2016 = int(bal_2016_str.replace(',', ''))
    bal_2015 = int(bal_2015_str.replace(',', ''))
    return bal_2016, bal_2015


def calculate_percentage_change(bal_2016: int, bal_2015: int) -> float:
    """Returns percentage change from 2015 to 2016 as a float."""
    change = (bal_2016 - bal_2015) / bal_2015 * 100.0
    return change


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in goodwill balance from 2015 to 2016.")
    parser.add_argument('--output', required=True, help='Output file to write the answer')
    args = parser.parse_args()

    # The scenario description containing the table (trimmed for brevity, but including the table row we need).
    scenario_text = """
    analog devices , inc .
    notes to consolidated financial statements 2014 ( continued ) depreciation expense for property , plant and equipment was $ 134.5 million , $ 130.1 million and $ 114.1 million in fiscal 2016 , 2015 and 2014 , respectively .
    ...
    ----
    Table:

    ||2016|2015|
    |-| -| -|
    |balance at beginning of year|$ 1636526|$ 1642438|
    |acquisition of hittite ( note 6 ) ( 1 )|2014|-1105 ( 1105 )|
    |goodwill adjustment related to other acquisitions ( 2 )|44046|3663|
    |foreign currency translation adjustment|-1456 ( 1456 )|-8470 ( 8470 )|
    |balance at end of year|$ 1679116|$ 1636526|
    ----
    """

    bal_2016, bal_2015 = extract_goodwill_balances(scenario_text)
    pct_change = calculate_percentage_change(bal_2016, bal_2015)

    # Round to one decimal as in expected answer (2.6%)
    answer = f"{pct_change:.1f}%"

    # Write the answer to the specified output file
    with open(args.output, 'w') as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()