import argparse
import re

def parse_amount(value_str: str) -> int:
    """Extract integer amount in thousands from string such as '-12807 ( 12807 )' or '83656'"""
    # First look for number inside parentheses
    m = re.search(r"\(([^)]+)\)", value_str)
    if m:
        num = m.group(1)
    else:
        # remove $ and commas
        num = value_str
    # remove any non digit or minus
    num = re.sub(r"[^0-9-]", "", num)
    if num == "":
        return 0
    return int(num)

def main(output_path: str):
    # Represent the provided table rows as tuples (year, field, raw_value)
    table_rows = [
        (2005, "deductions", "-15244 ( 15244 )"),
        (2006, "deductions", "-12807 ( 12807 )"),
        (2007, "deductions", "-80258 ( 80258 )"),
    ]

    deductions = {}
    for year, field, raw_val in table_rows:
        if field == "deductions":
            deductions[year] = parse_amount(raw_val)

    # We are asked for the increase in the deductions during 2006 and 2007
    inc = deductions[2007] - deductions[2006]

    with open(output_path, "w") as f:
        f.write(str(inc))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)