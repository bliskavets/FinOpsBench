import argparse
import re

TABLE = """|( in millions )|payments due by period total|payments due by period less than1 year|payments due by period 1 20133 years|payments due by period 3 20135 years|payments due by period more than5 years|
|-|-|-|-|-|-|
|operating lease obligations|$ 1245|$ 215|$ 348|$ 241|$ 441|
|capital purchase obligations1|12068|9689|2266|113|2014|
|other purchase obligations and commitments2|2692|1577|1040|55|20|
|tax obligations3|6120|490|979|979|3672|
|long-term debt obligations4|42278|1495|5377|8489|26917|
|other long-term liabilities5|1544|799|422|190|133|
|total6|$ 65947|$ 14265|$ 10432|$ 10067|$ 31183|"""

def clean_number(text: str) -> int:
    """Remove non-digit characters and convert to int."""
    cleaned = re.sub(r"[^0-9]", "", text)
    return int(cleaned) if cleaned else 0

def extract_values(table_str: str):
    capital_total = None
    overall_total = None

    for line in table_str.splitlines():
        if not line.startswith("|") or line.startswith("|-"):
            # skip header separator lines
            continue
        # Remove leading and trailing '|', then split
        parts = line.strip("|\n").split("|")
        # strip spaces
        parts = [p.strip() for p in parts]
        if len(parts) < 2:
            continue
        row_name = parts[0].lower()
        total_value_cell = parts[1]
        if row_name.startswith("capital purchase obligations"):
            capital_total = clean_number(total_value_cell)
        if row_name.startswith("total"):
            overall_total = clean_number(total_value_cell)

    if capital_total is None or overall_total is None:
        raise ValueError("Unable to locate required rows in the table.")

    return capital_total, overall_total

def compute_percentage(capital: int, total: int) -> str:
    percentage = (capital / total) * 100
    # round to nearest whole number as shown in the reference answer
    rounded = round(percentage)
    return f"{rounded}%"

def main(output_path: str):
    capital, total = extract_values(TABLE)
    answer = compute_percentage(capital, total)
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute percentage of capital purchase obligations w.r.t total contractual obligations.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)