import argparse, re, json, sys, os

def parse_amount(cell):
    """Convert cell like '$ 591.6' or '134.3' to float"""
    cell = cell.replace("$", "").strip()
    # Remove commas if any
    cell = cell.replace(",", "")
    if cell in ("", "2013", "-"):  # '2013' is placeholder in source meaning not applicable
        return None
    try:
        return float(cell)
    except ValueError:
        return None

def main(output_path):
    table = """
|contractual obligations|total|2008|2009 and 2010|2011 and 2012|2013 and thereafter|
|-|-|-|-|-|-|
|long-term debt|$ 104.3|$ 2013|$ 2013|$ 104.3|$ 2013|
|operating leases|134.3|35.4|50.0|28.6|20.3|
|purchase obligations|24.6|23.2|1.4|2013|2013|
|long-term income taxes payable|137.0|2013|57.7|53.9|25.4|
|other long-term liabilities|191.4|2013|47.3|17.1|127.0|
|total contractual obligations|$ 591.6|$ 58.6|$ 156.4|$ 203.9|$ 172.7|
"""
    lines = [l.strip() for l in table.strip().split("\n") if l.strip().startswith("|")]
    header = [h.strip() for h in lines[0].split("|")[1:-1]]  # remove empty first and last split parts
    # We just need first two columns: name and total
    operating_total = None
    grand_total = None
    for line in lines[2:]:  # skip header and separator
        parts = [p.strip() for p in line.split("|")[1:-1]]
        name = parts[0].lower()
        total_cell = parts[1]
        amt = parse_amount(total_cell)
        if name.startswith("operating leases"):
            operating_total = amt
        if name.startswith("total contractual obligations"):
            grand_total = amt
    if operating_total is None or grand_total is None or grand_total == 0:
        raise ValueError("Could not parse necessary values from table.")
    percentage = round((operating_total / grand_total) * 100)
    answer = f"{percentage}%"
    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    main(args.output)
