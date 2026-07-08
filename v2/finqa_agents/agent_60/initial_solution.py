import argparse, re, json, sys, textwrap

def extract_fair_values(text: str):
    """Return a dict mapping year to fair value (float) parsed from the scenario table."""
    # pattern looks like: fair value december 31 2008|$ 192|
    pattern = re.compile(r"fair value\s+december\s+31\s+(\d{4})[^\d$]*\$?\s*([\d,.]+)", re.IGNORECASE)
    matches = pattern.findall(text)
    fair_values = {}
    for year, value_str in matches:
        # remove commas and convert to float
        value = float(value_str.replace(',', ''))
        fair_values[int(year)] = value
    return fair_values


def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute percent change from old_value to new_value."""
    if old_value == 0:
        raise ValueError("Cannot compute percent change from zero.")
    return (new_value - old_value) / old_value * 100


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='Path to write the answer into')
    args = parser.parse_args()

    # Scenario description and table (only the relevant excerpt including the table lines).
    scenario_text = textwrap.dedent("""
    fair value december 31 2008|$ 192|
    calls at par|-28 ( 28 )|
    recovery of unrealized losses due to issuer calls|5|
    increase in fair value|11|
    fair value december 31 2009|180|
    calls at par|-94 ( 94 )|
    recovery of unrealized losses due to issuer calls|13|
    increase in fair value|7|
    fair value december 31 2010|$ 106|
    """)

    fair_values = extract_fair_values(scenario_text)

    # Ensure we have both years
    if 2008 not in fair_values or 2009 not in fair_values:
        print("Required fair value data for 2008 or 2009 not found in the scenario text.", file=sys.stderr)
        sys.exit(1)

    percent_change = compute_percent_change(fair_values[2008], fair_values[2009])

    # Format to two decimal places with sign if needed, matching -6.25%
    answer = f"{percent_change:.2f}%"

    with open(args.output, 'w') as f_out:
        f_out.write(answer)

if __name__ == "__main__":
    main()