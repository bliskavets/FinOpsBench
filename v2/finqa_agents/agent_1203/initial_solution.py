import argparse
import re
import json

def parse_amount(amount_str):
    """Convert an amount like "$ 72.6" or "72.6" to float 72.6"""
    if amount_str is None:
        return 0.0
    # Remove dollar sign and commas and any stray characters
    cleaned = amount_str.replace("$", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        # In the provided table, the string "2014" is used to denote n/a. Treat as 0.
        return 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The table from the scenario encoded as a multiline string for parsing
    table_str = """|contractual obligations|payments due by period total|payments due by period less than1 year|payments due by period 1-3years|payments due by period 4-5years|payments due by period after 5years|
|debt|$ 825.0|$ 2014|$ 825.0|$ 2014|$ 2014|
|operating leases|72.6|22.3|24.9|8.8|16.6|
|interest on debt|30.8|16.4|14.4|2014|2014|
|pension obligations ( a )|6.1|6.1|2014|2014|2014|
|capital commitment obligations ( b )|0.6|0.3|0.3|2014|2014|
|purchase and other commitments|16.4|13.7|2.7|2014|2014|
|total contractual cash obligations ( c ) ( d )|$ 951.5|$ 58.8|$ 867.3|$ 8.8|$ 16.6|"""

    rows = [r for r in table_str.strip().split("\n") if r.startswith("|")]
    # Skip header row
    data_rows = rows[1:]

    operating_leases_total = None
    total_contractual_cash_obligations = None

    for row in data_rows:
        # Split by '|' and strip spaces
        parts = [p.strip() for p in row.strip('|').split('|')]
        if not parts:
            continue
        label = parts[0].lower()
        total_amount_str = parts[1]

        if label.startswith('operating leases'):
            operating_leases_total = parse_amount(total_amount_str)
        elif label.startswith('total contractual cash obligations'):
            total_contractual_cash_obligations = parse_amount(total_amount_str)

    if operating_leases_total is None or total_contractual_cash_obligations is None:
        raise ValueError("Necessary data not found in the table.")

    percentage = (operating_leases_total / total_contractual_cash_obligations) * 100.0
    # Round to nearest whole number as percentage in the answer
    percentage_rounded = round(percentage)

    answer = f"{percentage_rounded}%"

    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == "__main__":
    main()