import argparse, re, json, sys

def extract_numbers_from_table(table_str):
    """Extract U.S. and total commitments for Dec 31 2010 from the Total row."""
    # Locate the line that starts with "|total|" ignoring case and whitespace
    total_line = None
    for line in table_str.splitlines():
        if line.lower().strip().startswith("|total|"):
            total_line = line
            break
    if total_line is None:
        raise ValueError("Total row not found in the table")

    # Now the line is something like:
    # |total|$ 722012|$ 222360|$ 944372|$ 1076738|
    # Split by '|' and strip
    cells = [c.strip() for c in total_line.split('|') if c.strip()]
    # Expected cells: ["total", "$ 722012", "$ 222360", "$ 944372", "$ 1076738"]
    if len(cells) < 4:
        raise ValueError("Unexpected table format in total row")

    us_val_str = cells[1]
    total_val_str = cells[3]

    def parse_dollar_number(s):
        # remove dollar sign, commas, spaces
        s_clean = re.sub(r'[^0-9]', '', s)
        if not s_clean:
            raise ValueError(f"Could not parse numeric value from '{s}'")
        return int(s_clean)

    us_val = parse_dollar_number(us_val_str)
    total_val = parse_dollar_number(total_val_str)

    return us_val, total_val

def compute_percentage(us_val, total_val, rounding=0):
    pct = us_val / total_val * 100
    if rounding is not None:
        pct = round(pct)
    return pct

SCENARIO_AND_TABLE = """
credit commitments and lines of credit the table below summarizes citigroup 2019s credit commitments as of december 31 , 2010 and december 31 , 2009: .

----
Table:

|in millions of dollars|december 31 2010 u.s .|december 31 2010 outside of u.s .|december 31 2010 total|december 31 2009|
|-|-|-|-|-|
|commercial and similar letters of credit|$ 1544|$ 7430|$ 8974|$ 7211|
|one- to four-family residential mortgages|2582|398|2980|1070|
|revolving open-end loans secured by one- to four-family residential properties|17986|2948|20934|23916|
|commercial real estate construction and land development|1813|594|2407|1704|
|credit card lines|573945|124728|698673|785495|
|commercial and other consumer loan commitments|124142|86262|210404|257342|
|total|$ 722012|$ 222360|$ 944372|$ 1076738|
----
"""

def main():
    parser = argparse.ArgumentParser(description="Compute answer for Citigroup credit commitment percentage question")
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()

    # Extract the table part from the scenario string (everything between the Table markers)
    table_match = re.search(r"Table:(.*)----", SCENARIO_AND_TABLE, re.DOTALL | re.IGNORECASE)
    if not table_match:
        # Fallback: use entire string
        table_str = SCENARIO_AND_TABLE
    else:
        table_str = table_match.group(1)

    us_val, total_val = extract_numbers_from_table(table_str)
    pct = compute_percentage(us_val, total_val)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()