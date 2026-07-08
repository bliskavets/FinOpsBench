import argparse
import re

# The scenario description and table provided
SCENARIO_TABLE = """
|plan category|equity compensation plan information number of securities to be issued upon exercise of outstanding options warrants and rights ( a )|equity compensation plan information weighted-average exercise price of outstanding options warrants and rights ( b )|equity compensation plan information number of securities remaining available for future issuance under equity compensation plans ( excluding securities reflected in column ( a ) ) ( c )|
|-|-|-|-|
|equity compensation plans approved by security holders|4852978|$ 26.69|5941210|
|equity compensation plans not approved by security holders|2013|2013|2013|
|total|4852978|$ 26.69|5941210|
"""


def extract_numbers_from_total_row(table_str: str):
    """Extract numeric values for columns (a) and (c) from the 'total' row.

    Returns
    -------
    tuple[int, int]
        (column_a_value, column_c_value)
    """
    total_line = None
    for line in table_str.splitlines():
        if line.strip().lower().startswith("|total"):
            total_line = line
            break

    if total_line is None:
        raise ValueError("Total row not found in the provided table.")

    # the line structure is |total|<a>|<b>|<c>|
    parts = [p.strip() for p in total_line.strip().split("|") if p.strip()]
    # parts should now be ["total", column_a, column_b, column_c]
    if len(parts) < 4:
        raise ValueError("Unexpected format for the total row: " + total_line)

    def to_int(val: str) -> int:
        # remove any non-digit characters (commas, $ signs, etc.)
        digits_only = re.sub(r"[^0-9]", "", val)
        return int(digits_only)

    column_a = to_int(parts[1])  # number of securities to be issued upon exercise
    column_c = to_int(parts[3])  # number remaining available for future issuance
    return column_a, column_c


def decide_answer(column_a: int, column_c: int) -> str:
    """Apply the interpretation that compares issued and remaining shares.

    We interpret column (c) as the amount of shares that have effectively been
    *issued or allocated* so far, while column (a) represents shares that are
    still *remaining* to be distributed upon option exercise. If the already
    issued/allotted shares (c) exceed the shares still remaining (a), we answer
    'yes'. Otherwise 'no'.
    """
    shares_issued = column_c
    shares_remaining = column_a
    return "yes" if shares_issued > shares_remaining else "no"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    col_a, col_c = extract_numbers_from_total_row(SCENARIO_TABLE)
    answer = decide_answer(col_a, col_c)

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
