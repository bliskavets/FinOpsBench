import argparse, re, textwrap, json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Embedded scenario text (only the fragment that contains the markdown style table)
    scenario = textwrap.dedent("""
    |year|gallons|average price per gallon|aircraft fuel expense|percent of total mainline operating expenses|
    |-|-|-|-|-|
    |2014|3644|$ 2.91|$ 10592|33.2% ( 33.2 % )|
    |2013 ( a )|3608|3.08|11109|35.4|
    |2012 ( a )|3512|3.19|11194|35.8|
    """)

    # Step 1: extract the table rows
    rows = []
    for line in scenario.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        # Skip header divider row
        if set(line) <= {"|", "-"}:
            continue
        # Split the markdown row into cells
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)

    # Build a list of dicts keyed by header
    header = rows[0]
    data_rows = rows[1:]
    table = []
    for r in data_rows:
        entry = {h: v for h, v in zip(header, r)}
        table.append(entry)

    # Step 2: locate the 2013 row (may contain annotation "( a )")
    row_2013 = None
    for r in table:
        if re.search(r"^2013", r["year"]):
            row_2013 = r
            break

    if row_2013 is None:
        raise ValueError("2013 row not found in table")

    # Step 3: extract aircraft fuel expense (strip $ and commas, convert to float)
    fuel_expense_raw = row_2013["aircraft fuel expense"]
    fuel_expense_value = float(re.sub(r"[^0-9.]", "", fuel_expense_raw))

    # Step 4: extract percent of total operating expenses and convert to decimal
    percent_raw = row_2013["percent of total mainline operating expenses"]
    # The percent cell might include additional text; extract the first number
    percent_match = re.search(r"[0-9]+\.?[0-9]*", percent_raw)
    if not percent_match:
        raise ValueError("Percent value not found")
    percent_value = float(percent_match.group()) / 100.0  # convert to proportion

    # Step 5: compute total mainline operating expenses
    total_expenses = fuel_expense_value / percent_value

    # The correct answer is expected to be an integer (in millions). Round to nearest integer.
    answer = str(int(round(total_expenses)))

    # Write answer
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()