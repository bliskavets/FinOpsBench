import argparse, re, statistics, sys, json, textwrap

def extract_rates(table_text):
    """Extract the effective income tax rates for 2012 and 2011 from the markdown style table."""
    # Locate the row that starts with the key phrase (case-insensitive)
    pattern = re.compile(r"^\|\s*effective income tax rate on continuing operations\s*\|(.*?)\|(.*?)\|", re.IGNORECASE)
    for line in table_text.splitlines():
        m = pattern.match(line.strip())
        if m:
            # Remove any non-digit / non-dot / non-minus characters (like % or parentheses)
            rates = []
            for cell in m.groups():
                # There may be things like "74% ( 74 % )". We'll take the first number we encounter.
                num_match = re.search(r"(-?\d+\.?\d*)", cell)
                if num_match:
                    rates.append(float(num_match.group(1)))
            return rates
    raise ValueError("Could not find the required row in the table")

def main(output_path):
    # The table from the scenario (embedded so we can parse it programmatically)
    table_text = textwrap.dedent("""
    ||2012|2011|
    |-| -| -|
    |statutory rate applied to income from continuing operations before income taxes|35% ( 35 % )|35% ( 35 % )|
    |effects of foreign operations including foreign tax credits|18|6|
    |change in permanent reinvestment assertion|2014|5|
    |adjustments to valuation allowances|21|14|
    |tax law changes|2014|1|
    |effective income tax rate on continuing operations|74% ( 74 % )|61% ( 61 % )|
    """)

    rates = extract_rates(table_text)
    if len(rates) != 2:
        raise ValueError("Expected exactly two rates for 2012 and 2011, got: {}".format(rates))

    average_rate = sum(rates) / len(rates)

    # According to the question, answer should be expressed as a numeric value (not percentage string)
    answer = str(average_rate)

    with open(output_path, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average effective income tax rate on continuing operations for 2012 & 2011")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written")
    args = parser.parse_args()

    main(args.output)