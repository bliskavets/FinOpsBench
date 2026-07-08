import argparse
import re

def parse_interest_rate_values(table_text):
    """Parses the table text and returns the 2016 and 2017 values for the row that starts with
    'interest rates'. Returned values are integers.
    """
    # Split into lines and keep only lines that look like table rows (contain '|')
    rows = [line.strip() for line in table_text.splitlines() if '|' in line]

    interest_row = None
    for row in rows:
        # Remove leading/ trailing pipes and split
        cols = [col.strip() for col in row.strip('|').split('|')]
        if len(cols) < 4:
            continue  # header or malformed
        # We expect first column like "interest rates" (case-insensitive, ignore possible leading $ sign)
        if re.match(r"interest\s+rates", cols[0], flags=re.IGNORECASE):
            interest_row = cols
            break

    if interest_row is None:
        raise ValueError("Could not find 'interest rates' row in table")

    # Columns layout (after stripping first header row) should be:
    # ["interest rates", "$ 40", "$ 45", "$ 47"]
    def to_int(value_str):
        # remove dollar sign, commas, parentheses, spaces
        clean = re.sub(r"[^0-9\-]", "", value_str)
        # Just in case it's empty (should not be)
        return int(clean)

    value_2017 = to_int(interest_row[1])
    value_2016 = to_int(interest_row[2])
    return value_2016, value_2017


def compute_percentage_change(old, new):
    # (new - old) / old * 100, rounded to nearest integer
    change = (new - old) / old * 100
    # Round to nearest integer using standard rounding rules
    return int(round(change))


def main(output_path):
    # The table from the scenario (embedded). In a real environment this might be passed or read, but
    # here we include it verbatim so that the logic works programmatically.
    table = """
    |$ in millions|year ended december 2017|year ended december 2016|year ended december 2015|
    |-|-|-|-|
    |interest rates|$ 40|$ 45|$ 47|
    |equity prices|24|25|26|
    |currency rates|12|21|30|
    |commodity prices|13|17|20|
    |diversification effect|-35 ( 35 )|-45 ( 45 )|-47 ( 47 )|
    |total|$ 54|$ 63|$ 76|
    """

    value_2016, value_2017 = parse_interest_rate_values(table)
    pct_change = compute_percentage_change(value_2016, value_2017)

    answer = f"{pct_change}%"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage change in average daily VaR for interest rates risk category between 2016 and 2017.")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()
    main(args.output)
