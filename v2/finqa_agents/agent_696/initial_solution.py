import argparse, re, json, sys, os, textwrap

def extract_amount(value_str: str) -> float:
    """Convert a string like "$ 293.9" to float 293.9 or "-2.5 ( 2.5 )" to -2.5"""
    # remove dollar sign, commas, parentheses text etc.
    # we only need the first signed or unsigned float number in the string
    match = re.search(r"[-+]?[0-9]*\.?[0-9]+", value_str.replace(",", ""))
    if not match:
        raise ValueError(f"Cannot parse numerical value from '{value_str}'")
    return float(match.group())

# The quoted table from the scenario as a raw multiline string
TABLE_TEXT = textwrap.dedent("""
||amount ( in millions )|
|-|-|
|2015 net revenue|$ 293.9|
|retail electric price|39.0|
|net gas revenue|-2.5 ( 2.5 )|
|volume/weather|-5.1 ( 5.1 )|
|other|-8.1 ( 8.1 )|
|2016 net revenue|$ 317.2|
""")


def parse_table(table_text: str):
    """Parse the markdown-style table and return dict of row name -> value string"""
    rows = {}
    for line in table_text.splitlines():
        line = line.strip()
        # interested only in lines that start with | and have at least 2 pipe separators
        if line.startswith("|") and line.count("|") >= 2:
            # split but ignore empty first and last since table lines start and end with |
            parts = [p.strip() for p in line.split("|")[1:-1]]
            if len(parts) >= 2:
                key, value = parts[0].lower(), parts[1]
                rows[key] = value
    return rows


def compute_net_change():
    table = parse_table(TABLE_TEXT)
    # Fetch the value strings
    value_2015_str = table.get("2015 net revenue")
    value_2016_str = table.get("2016 net revenue")
    if value_2015_str is None or value_2016_str is None:
        raise KeyError("Could not find necessary rows in the table.")

    v2015 = extract_amount(value_2015_str)
    v2016 = extract_amount(value_2016_str)
    net_change = round(v2016 - v2015, 1)  # keep one decimal as in example
    return net_change


def main():
    parser = argparse.ArgumentParser(description="Compute net change in net revenue for Entergy New Orleans, Inc. for 2016 vs 2015.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written.")
    args = parser.parse_args()

    change = compute_net_change()
    answer = str(change)

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()