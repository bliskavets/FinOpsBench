import argparse
import re
import textwrap


def extract_operating_leases_numbers(table_str: str):
    """Extract numeric values for the Operating Leases row from a markdown table.

    Returns a list containing the seven numbers (2015, 2016, 2017, 2018, 2019,
    thereafter, total) as floats.
    """
    # Remove common leading whitespace so the row truly starts with '|'
    table_str = textwrap.dedent(table_str)

    # Locate the operating-leases line (case-insensitive)
    pattern = re.compile(r"^[^\S\r\n]*\|\s*operating leases\s*\|.*", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(table_str)
    if not match:
        raise ValueError("Operating Leases row not found in table")

    row = match.group(0)

    # Split into columns; the first element will be empty because the line starts with '|'
    parts = [p.strip() for p in row.split('|')][2:]  # skip leading empty cell and the label "operating leases"

    numbers = []
    for p in parts:
        num_str = re.sub(r"[^0-9.\-]", "", p)  # keep digits, minus sign, dot
        if num_str:
            numbers.append(float(num_str))

    if len(numbers) != 7:
        raise ValueError(f"Expected 7 numeric columns, found {len(numbers)}")
    return numbers


def calculate_percentage_due_after_2019(numbers):
    """Calculate the percentage of operating lease obligations due *after* 2019.

    The `numbers` list must be the 7-element list produced by
    `extract_operating_leases_numbers`.
    """
    thereafter = numbers[5]   # "thereafter" column value
    total = numbers[6]        # total column value

    if total == 0:
        raise ZeroDivisionError("Total value is zero; cannot compute percentage")

    percentage = round((thereafter / total) * 100)  # round to nearest whole number
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # The relevant portion of the scenario's markdown table (copied verbatim).
    table_markdown = """
        |description of commitment ( in millions )|description of commitment 2015|description of commitment 2016|description of commitment 2017|description of commitment 2018|description of commitment 2019|description of commitment thereafter|total|
        |-|-|-|-|-|-|-|-|
        |operating leases|$ 427|$ 399|$ 366|$ 311|$ 251|$ 1050|$ 2804|
        |capital leases|36|35|1|1|1|2014|74|
        |long-term debt ( 1 )|46|145|79|56|37|1488|1851|
        |endorsement contracts ( 2 )|991|787|672|524|349|1381|4704|
        |product purchase obligations ( 3 )|3688|2014|2014|2014|2014|2014|3688|
        |other ( 4 )|309|108|78|7|3|12|517|
        |total|$ 5497|$ 1474|$ 1196|$ 899|$ 641|$ 3931|$ 13638|
    """

    numbers = extract_operating_leases_numbers(table_markdown)
    answer = calculate_percentage_due_after_2019(numbers)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
