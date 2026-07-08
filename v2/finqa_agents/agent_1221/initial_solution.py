import argparse
import re
import csv
import io

# Raw table as appeared in the scenario description
RAW_TABLE = """period,total number of shares purchased ( 1 ),average price paid per share,total number of shares purchased as part of publicly announced plans or programs,approximate dollar value of shares that may yet be purchasedunder the plans or programs ( in millions )\n|october 2010|722890|$ 50.76|722890|$ 369.1|\n|november 2010|400692|$ 51.81|400692|$ 348.3|\n|december 2010|337100|$ 50.89|337100|$ 331.1|\n|total fourth quarter|1460682|$ 51.08|1460682|$ 331.1|"""


def parse_table(raw_table: str):
    """Parses the markdown-styled table embedded in the scenario and returns a list of rows"""
    rows = []
    # Remove the header line (already converted) and split by newline skipping the first CSV header
    stream = io.StringIO(raw_table)
    reader = csv.reader(stream)
    header = next(reader)  # skip header names
    # The markdown rows still contain '|' delimiters at both ends, strip them and split again
    for line in stream.getvalue().splitlines()[1:]:
        if not line.strip():
            continue
        # Each data row looks like "|october 2010|722890|...|"
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) != len(header):
            # Skip malformed lines (e.g., markdown separator) or continue parsing leniently
            continue
        row_dict = dict(zip(header, parts))
        rows.append(row_dict)
    return rows


def get_shares(rows, period_keyword):
    """Returns the integer value of 'total number of shares purchased ( 1 )' for a period containing the keyword"""
    for row in rows:
        if period_keyword.lower() in row['period'].lower():
            value_str = row['total number of shares purchased ( 1 )']
            # Remove commas (if any) and convert to int
            value_int = int(re.sub(r'[^0-9]', '', value_str))
            return value_int
    raise ValueError(f"Period '{period_keyword}' not found in table")


def calculate_portion(october_shares: int, total_q4_shares: int) -> str:
    portion = october_shares / total_q4_shares * 100
    # Round to one decimal place as presented in the document
    return f"{portion:.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to the output file')
    args = parser.parse_args()

    rows = parse_table(RAW_TABLE)

    october_shares = get_shares(rows, 'october 2010')
    total_q4_shares = get_shares(rows, 'total fourth quarter')

    answer = calculate_portion(october_shares, total_q4_shares)

    with open(args.output, 'w') as f:
        f.write(answer)


if __name__ == '__main__':
    main()
