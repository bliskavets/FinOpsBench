import argparse
import re

TABLE_TEXT = """
|contractual obligations|payments due by period total|payments due by period less than 1 year|payments due by period 1-3 years|payments due by period 3-5 years|payments due by period more than 5 years|
|-|-|-|-|-|-|
|operating leases|$ 43438|$ 6581|$ 11582|$ 9263|$ 16012|
|purchase obligations|5078|422|2251|2405|0|
|total|$ 48516|$ 7003|$ 13833|$ 11668|$ 16012|
"""

def extract_number(cell: str) -> int:
    """Utility to extract integer from a table cell like "$ 43438" or "5078"."""
    # remove dollar signs, commas, spaces
    cleaned = re.sub(r"[^0-9]", "", cell)
    return int(cleaned)


def compute_percentage():
    lines = [line.strip() for line in TABLE_TEXT.strip().split("\n") if line.strip()]
    # Skip header (first 2 lines)
    data_lines = lines[2:]
    purchase_total = None
    grand_total = None
    for line in data_lines:
        # split by '|', the first and last are empty because of leading/trailing |
        parts = [p.strip() for p in line.split('|')[1:-1]]
        obligation_type = parts[0].lower()
        total_cell = parts[1]
        if obligation_type.startswith('purchase obligations'):
            purchase_total = extract_number(total_cell)
        elif obligation_type == 'total':
            grand_total = extract_number(total_cell)
    if purchase_total is None or grand_total is None:
        raise ValueError("Could not find necessary values in the table.")
    percentage = round((purchase_total / grand_total) * 100)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer string')
    args = parser.parse_args()

    answer = compute_percentage()
    with open(args.output, 'w') as f:
        f.write(answer)

if __name__ == '__main__':
    main()