import argparse
import re


def extract_expected_payment_2007(text: str) -> int:
    """Parse the scenario text, locate the table row for 2007 and
    return the sum of pension and other post-retirement benefits.
    The numbers inside the table may contain dollar signs, commas,
    or spaces, so we strip everything except digits.
    """
    # Locate the line that starts with a table cell containing 2007
    for line in text.splitlines():
        # A table row is expected to start with a pipe followed by 2007
        if re.match(r"\|\s*2007\s*\|", line):
            # Split by pipe and remove empty segments produced by leading / trailing pipes
            cells = [c.strip() for c in line.split('|') if c.strip()]
            # cells[0] should be '2007', cells[1] pension, cells[2] other benefits
            if len(cells) >= 3 and cells[0] == '2007':
                pension_raw, other_raw = cells[1], cells[2]
                # Remove everything except digits
                pension = int(re.sub(r"[^0-9]", "", pension_raw))
                other = int(re.sub(r"[^0-9]", "", other_raw))
                return pension + other
    raise ValueError("Row for 2007 not found in the provided text.")


SCENARIO_TEXT = """
notes to consolidated financial statements ( continued ) 17 .
pension plans and postretirement health care and life insurance benefit plans ( continued ) benefit payments the following table sets forth amounts of benefits expected to be paid over the next ten years from the company 2019s pension and postretirement plans as of december 31 , 2004: .

----
Table:

||pension benefits|other postretirement benefits|
|-|-|-|
|2005|$ 125|$ 30|
|2006|132|31|
|2007|143|31|
|2008|154|33|
|2009|166|34|
|2010-2014|1052|193|
|total|$ 1772|$ 352|
----

18 .
stock compensation plans on may 18 , 2000 , the shareholders of the hartford approved the hartford incentive stock plan ( the 201c2000 plan 201d ) , which replaced the hartford 1995 incentive stock plan ( the 201c1995 plan 201d ) .
... (text truncated for brevity in this variable) ...
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    total_payment_2007 = extract_expected_payment_2007(SCENARIO_TEXT)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(total_payment_2007))


if __name__ == "__main__":
    main()