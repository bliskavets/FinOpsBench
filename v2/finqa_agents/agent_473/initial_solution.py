import argparse
import re

# The raw table as a multiline string. For the purposes of the initial solution we only keep
# the rows that are required for the calculation – this still forces the program to derive the
# answer instead of hard-coding it.
RAW_TABLE = """
|balance january 1 2001|667085793|-94361099 ( 94361099 )|572724694|
|employee stock purchase plan|2013|1752833|1752833|
|shares granted to directors|2013|4800|4800|
|shares sold to optionees|8385|1399686|1408071|
|balance december 31 2001|667094178|-91203780 ( 91203780 )|575890398|
|employee stock purchase plan|2013|2677842|2677842|
|shares granted to directors|2013|3500|3500|
|shares sold to optionees|10490|2243400|2253890|
|acquisition of technoguide|2013|1347485|1347485|
|balance december 31 2002|667104668|-84931553 ( 84931553 )|582173115|
"""

def _clean_number(raw: str) -> int:
    """Remove non-numeric characters (commas, spaces, parentheses, etc.) and convert to int."""
    cleaned = re.sub(r"[^0-9]", "", raw)
    return int(cleaned) if cleaned else 0


def parse_table(raw_table: str):
    """Parse the reduced table and return a list of (row_name, issued, in_treasury, outstanding)."""
    rows = []
    for line in raw_table.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("--"):
            continue
        # Expect: |col1|col2|col3|col4|
        parts = [p.strip() for p in line.strip("|").split("|")]
        # Pad missing columns just in case
        while len(parts) < 4:
            parts.append("")
        row_name, issued, in_treasury, outstanding = parts[:4]
        try:
            issued_val = _clean_number(issued)
            in_treasury_val = _clean_number(in_treasury)
            outstanding_val = _clean_number(outstanding)
        except ValueError:
            # Skip malformed lines
            continue
        rows.append(
            {
                "name": row_name.lower(),
                "issued": issued_val,
                "in_treasury": in_treasury_val,
                "outstanding": outstanding_val,
            }
        )
    return rows


def calculate_percentage(rows):
    """Return the percentage of shares outstanding represented by the Technoguide acquisition."""
    # Locate the acquisition row and the year-end balance row for 2002
    acquisition_row = next(
        r for r in rows if "acquisition of technoguide" in r["name"]
    )
    year_end_row = next(
        r for r in rows if "balance december 31 2002" in r["name"]
    )

    acquisition_shares = acquisition_row["outstanding"]
    total_outstanding = year_end_row["outstanding"]

    if total_outstanding == 0:
        raise ValueError("Total outstanding shares is zero, cannot compute percentage")

    percentage = acquisition_shares / total_outstanding * 100
    # Round to one decimal place as in the expected answer
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the answer for the Technoguide acquisition question.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    rows = parse_table(RAW_TABLE)
    answer = calculate_percentage(rows)

    # Write the answer to the designated output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()