import argparse
import re

# The scenario description and table (embedded for this deterministic initial solution).
SCENARIO_TABLE = """
||12/31/2009|12/31/2010|12/31/2011|12/31/2012|12/31/2013|12/31/2014|
|-|-|-|-|-|-|-|
|united parcel service inc .|$ 100.00|$ 130.29|$ 135.35|$ 140.54|$ 205.95|$ 223.79|
|standard & poor 2019s 500 index|$ 100.00|$ 115.06|$ 117.48|$ 136.26|$ 180.38|$ 205.05|
|dow jones transportation average|$ 100.00|$ 126.74|$ 126.75|$ 136.24|$ 192.61|$ 240.91|
"""

TARGET_DATE = "12/31/2014"
UPS_ROW_IDENTIFIER = "united parcel service inc ."
SP500_ROW_IDENTIFIER = "standard & poor 2019s 500 index"


def parse_table(table_str: str):
    """Parse the markdown table into list of rows where each row is list of cells."""
    rows = []
    lines = [l.strip() for l in table_str.strip().splitlines() if l.strip()]
    # Skip the alignment line starting with |- because it contains only dashes and pipes
    for line in lines:
        if line.startswith("|-"):
            continue
        if line.startswith("||"):
            # header line has double pipe at start: remove first pipe to normalize splitting later
            line = line[1:]
        # Now split by "|" but ignore leading/trailing empty after split
        parts = [p.strip() for p in line.split("|") if p != ""]
        rows.append(parts)
    return rows


def extract_value(rows, row_identifier, target_date):
    header = rows[0]
    try:
        col_idx = header.index(target_date)
    except ValueError:
        raise ValueError(f"Date {target_date} not found in table header")

    for row in rows[1:]:
        if row[0].lower() == row_identifier.lower():
            raw_val = row[col_idx]
            # clean $ and commas
            num = float(re.sub(r"[^0-9.]+", "", raw_val))
            return num
    raise ValueError(f"Row with identifier '{row_identifier}' not found")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = parse_table(SCENARIO_TABLE)

    ups_val = extract_value(rows, UPS_ROW_IDENTIFIER, TARGET_DATE)
    sp500_val = extract_value(rows, SP500_ROW_IDENTIFIER, TARGET_DATE)

    difference = round(ups_val - sp500_val, 2)
    answer = f"{difference}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()