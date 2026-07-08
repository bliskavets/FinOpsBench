import argparse, re, json, sys, textwrap

def extract_asset_retirement_obligations(table_str):
    """Extract the two numbers corresponding to asset retirement obligations as of January 1 for 2003 and 2002."""
    # We look for the first row that starts with the keyword (ignoring casing and spaces)
    obligations_row = None
    for line in table_str.splitlines():
        if line.lower().startswith("|asset retirement obligations as of january 1"):
            obligations_row = line
            break
    if obligations_row is None:
        raise ValueError("Could not find the asset retirement obligations row in the table.")

    # The row is pipe-separated. After the first pipe are the two columns we need.
    parts = obligations_row.strip().split("|")
    # parts[0] is an empty string because the line starts with a pipe.
    # parts[1] is the row title, parts[2] and parts[3] contain the numbers with a dollar sign.
    if len(parts) < 4:
        raise ValueError("Unexpected table format for obligations row: " + obligations_row)

    # Extract numeric values from the two target columns.
    values = []
    for raw in parts[2:4]:
        match = re.search(r"\$\s*([\d,]+)", raw)
        if not match:
            raise ValueError(f"Could not parse dollar amount from '{raw}'.")
        num_str = match.group(1).replace(",", "")
        values.append(int(num_str))
    if len(values) != 2:
        raise ValueError("Did not extract exactly two numeric values.")
    return values[0], values[1]  # 2003, 2002


def compute_average(val1, val2):
    return (val1 + val2) / 2.0


def main():
    parser = argparse.ArgumentParser(description="Compute average asset retirement obligations as of Jan 1 2002 and 2003.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # The table extracted from the scenario (embedded for deterministic computation)
    table_str = textwrap.dedent("""
        |( in millions )|2003|pro forma2002 ( a )|
        |-|-|-|
        |asset retirement obligations as of january 1|$ 339|$ 316|
        |liabilities incurred during 2003 ( b )|32|2013|
        |liabilities settled during 2003 ( c )|-42 ( 42 )|2013|
        |accretion expense ( included in depreciation depletion and amortization )|20|23|
        |revisions of previous estimates|41|2013|
        |asset retirement obligations as of december 31|$ 390|$ 339|
    """)

    val_2003, val_2002 = extract_asset_retirement_obligations(table_str)
    avg = compute_average(val_2003, val_2002)

    # Write the answer as a plain string (no newline necessary but add one for readability)
    with open(args.output, "w", encoding="utf-8") as f_out:
        # Ensure the answer is formatted exactly as expected (e.g., '327.5')
        # If the average is an integer, keep one decimal place like 327.0 – but in this case it's 327.5
        answer_str = str(avg).rstrip("0").rstrip(".") if avg % 1 == 0 else str(avg)
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
